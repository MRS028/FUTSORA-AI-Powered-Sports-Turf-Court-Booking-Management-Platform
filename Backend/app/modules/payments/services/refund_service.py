"""Refunds. Rule number one: never say money was returned until the gateway says so."""

import logging
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, BusinessRuleError, ConflictError, NotFoundError
from app.core.pagination import PageParams
from app.integrations.payments.sslcommerz.schemas import RefundResult
from app.integrations.payments.sslcommerz.service import SSLCommerzGateway
from app.modules.app_settings.services.runtime_settings import RuntimeSettings
from app.modules.bookings.models import Booking, BookingStatus
from app.modules.bookings.repositories.booking_repository import BookingRepository
from app.modules.courts.repositories.court_repository import CourtRepository
from app.modules.notifications.services import events
from app.modules.payments.models import (
    Payment,
    PaymentGateway,
    PaymentStatus,
    Refund,
    RefundStatus,
)
from app.modules.payments.repositories.refund_repository import OPEN_OR_DONE, RefundRepository
from app.modules.payments.schemas.refund import (
    MyRefundSummary,
    RefundQuote,
    RefundRequest,
    RefundUpdate,
)
from app.modules.payments.services.payment_rules import can_change
from app.modules.payments.services.payment_service import new_transaction_id
from app.modules.payments.services.refund_rules import excess_payment, policy_refund
from app.modules.payments.services.settlement import NEEDS_REFUND
from app.modules.users.models import User
from app.modules.venues.repositories.venue_repository import VenueRepository

logger = logging.getLogger(__name__)

REFUNDABLE_PAYMENTS = (PaymentStatus.PAID, PaymentStatus.PARTIALLY_REFUNDED)


class RefundService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.refunds = RefundRepository(session)
        self.bookings = BookingRepository(session)
        self.courts = CourtRepository(session)
        self.venues = VenueRepository(session)

    async def quote(self, payment_id: int) -> RefundQuote:
        payment = await self.session.get(Payment, payment_id)
        if payment is None:
            raise NotFoundError("Payment not found")
        policy_amount, refundable = await self._amounts(payment)
        return RefundQuote(
            payment_id=payment.id, policy_amount=policy_amount, refundable_amount=refundable
        )

    async def request_refund(
        self, admin: User, payment_id: int, data: RefundRequest, gateway: SSLCommerzGateway | None
    ) -> Refund:
        payment = await self.refunds.lock_payment(payment_id)
        if payment is None:
            raise NotFoundError("Payment not found")
        policy_amount, refundable = await self._amounts(payment)

        amount = data.amount if data.amount is not None else policy_amount
        if amount <= 0:
            raise BusinessRuleError(
                "The venue policy gives no refund here; send an amount to override it"
            )
        if amount > refundable:
            raise BusinessRuleError(f"At most {refundable} BDT can be refunded for this payment")

        is_online = payment.gateway == PaymentGateway.SSLCOMMERZ
        if is_online and gateway is None:
            raise BusinessRuleError("Online refunds need the payment gateway to be configured")
        if is_online and not payment.gateway_transaction_id:
            raise BusinessRuleError("This payment has no bank transaction id to refund against")

        refund = Refund(
            payment_id=payment.id,
            amount=amount,
            refund_transaction_id=new_transaction_id("RF"),
            status=RefundStatus.REQUESTED,
            reason=data.reason,
            requested_by=admin.id,
        )
        self.refunds.add(refund)

        if not is_online:
            # offline refund: staff nijei taka ferot diyeche
            refund.status = RefundStatus.REFUNDED
            await self._update_payment(payment)
            await events.refund_changed(self.session, refund, payment)
            return await self._save(refund)

        # gateway call er age save kori, jate network fail holeo record thake
        await self.session.commit()
        assert gateway is not None and payment.gateway_transaction_id is not None
        try:
            result = await gateway.request_refund(
                payment.gateway_transaction_id,
                refund.refund_transaction_id,
                refund.amount,
                refund.reason,
            )
        except AppError:
            # we do not know whether the gateway got it, so it stays "requested"
            logger.warning("Refund %s: no answer from the gateway", refund.id)
            await self.session.refresh(refund)
            return refund

        self._apply_request_result(refund, result)
        await events.refund_changed(self.session, refund, payment)
        return await self._save(refund)

    async def refund_after_cancel(
        self, actor: User, booking: Booking, gateway: SSLCommerzGateway | None
    ) -> None:
        """Ask the gateway for the policy refund of a cancelled booking.

        It never makes the cancel fail: if anything goes wrong the payment simply stays in
        the admin's list, where a person can refund it by hand.
        """
        if gateway is None:
            return
        if not (await RuntimeSettings.load(self.session)).get("auto_refund_on_cancel"):
            return
        statement = select(Payment.id).where(
            Payment.booking_id == booking.id,
            Payment.gateway == PaymentGateway.SSLCOMMERZ,
            Payment.status.in_(REFUNDABLE_PAYMENTS),
        )
        for payment_id in list(await self.session.scalars(statement)):
            try:
                payment = await self.session.get(Payment, payment_id)
                assert payment is not None
                amount, _ = await self._amounts(payment)
                if amount <= 0:
                    continue  # inside the no-refund window: a person decides
                request = RefundRequest(amount=amount, reason="Automatic refund after cancellation")
                await self.request_refund(actor, payment_id, request, gateway)
            except AppError:
                await self.session.rollback()
                logger.warning("Automatic refund of payment %s did not work", payment_id)
        await self.session.refresh(booking)

    async def synchronize(self, refund_id: int, gateway: SSLCommerzGateway) -> Refund:
        refund = await self._get(refund_id)
        if refund.status in (RefundStatus.REFUNDED, RefundStatus.FAILED):
            return refund
        if not refund.gateway_reference:
            raise ConflictError(
                "The gateway never confirmed this request. Check the merchant panel, then add "
                "the gateway_reference or mark it failed"
            )

        result = await gateway.check_refund(refund.gateway_reference)
        payment = await self.refunds.lock_payment(refund.payment_id)
        assert payment is not None
        await self.session.refresh(refund)

        if result.status == "refunded" and refund.status != RefundStatus.REFUNDED:
            refund.status = RefundStatus.REFUNDED
            await self._update_payment(payment)
            await events.refund_changed(self.session, refund, payment)
        elif result.status != "processing":
            # "cancelled" is described unclearly in the documentation, so we do not guess
            logger.warning("Refund %s: gateway says %s, check manually", refund.id, result.status)
        return await self._save(refund)

    async def update_unknown(self, refund_id: int, data: RefundUpdate) -> Refund:
        refund = await self._get(refund_id)
        payment = await self.session.get(Payment, refund.payment_id)
        assert payment is not None
        if refund.status not in (RefundStatus.REQUESTED, RefundStatus.PROCESSING):
            raise ConflictError(f"A {refund.status} refund cannot be changed")

        if data.mark_failed:
            refund.status = RefundStatus.FAILED
        else:
            refund.gateway_reference = data.gateway_reference
            refund.status = RefundStatus.PROCESSING  # success only after synchronize
        await events.refund_changed(self.session, refund, payment)
        return await self._save(refund)

    async def list_for_payment(
        self, payment_id: int, params: PageParams
    ) -> tuple[list[Refund], int]:
        return await self.refunds.list_for_payment(payment_id, params.offset, params.size)

    async def list_for_user(
        self, user: User, params: PageParams, status: RefundStatus | None
    ) -> tuple[list[dict], int]:
        return await self.refunds.list_for_user(user.id, params.offset, params.size, status)

    async def summary_for_user(self, user: User) -> MyRefundSummary:
        refunded, in_progress, failed = await self.refunds.summary_for_user(user.id)
        return MyRefundSummary(refunded=refunded, in_progress=in_progress, failed=failed)

    async def list_refunds(
        self, params: PageParams, status: RefundStatus | None
    ) -> tuple[list[Refund], int]:
        return await self.refunds.list_refunds(params.offset, params.size, status)

    async def _amounts(self, payment: Payment) -> tuple[Decimal, Decimal]:
        """Return (what the policy gives, the most that can still be refunded)."""
        if payment.status not in REFUNDABLE_PAYMENTS:
            raise BusinessRuleError(f"A {payment.status} payment cannot be refunded")

        booking = await self.bookings.get(payment.booking_id)
        assert booking is not None
        already = await self.refunds.total(payment.id, OPEN_OR_DONE)
        left = payment.amount - already

        if booking.status == BookingStatus.CANCELLED:
            if payment.validation_status == NEEDS_REFUND:
                return left, left  # paid after the booking was already cancelled

            court = await self.courts.get(booking.court_id)
            assert court is not None and booking.cancelled_at is not None
            policy = await self.venues.get_policy(court.venue_id)
            if policy is None:
                return Decimal("0.00"), left
            allowed = policy_refund(
                payment.amount,
                policy.refund_percent,
                policy.cancellation_window_hours,
                booking.start_at,
                booking.cancelled_at,
            )
            return max(min(allowed - already, left), Decimal("0.00")), left

        if payment.validation_status == NEEDS_REFUND:
            held = await self.refunds.booking_money_held(booking.id)
            excess = excess_payment(held, booking.total_price, left)
            return excess, excess

        raise BusinessRuleError("Cancel the booking before refunding its payment")

    def _apply_request_result(self, refund: Refund, result: RefundResult) -> None:
        refund.gateway_reference = result.reference
        # "success" only means the gateway accepted the request, not that money moved
        if result.status in ("success", "processing"):
            refund.status = RefundStatus.PROCESSING
        else:
            logger.warning("Refund %s refused: %s", refund.id, result.error)
            refund.status = RefundStatus.FAILED

    async def _update_payment(self, payment: Payment) -> None:
        refunded = await self.refunds.total(payment.id, (RefundStatus.REFUNDED,))
        new_status = (
            PaymentStatus.REFUNDED
            if refunded >= payment.amount
            else PaymentStatus.PARTIALLY_REFUNDED
        )
        if payment.status != new_status and can_change(payment.status, new_status):
            payment.status = new_status
        if payment.validation_status == NEEDS_REFUND:
            payment.validation_status = "refund_done"

    async def _get(self, refund_id: int) -> Refund:
        refund = await self.refunds.get(refund_id)
        if refund is None:
            raise NotFoundError("Refund not found")
        return refund

    async def _save(self, refund: Refund) -> Refund:
        await self.session.commit()
        await self.session.refresh(refund)
        return refund
