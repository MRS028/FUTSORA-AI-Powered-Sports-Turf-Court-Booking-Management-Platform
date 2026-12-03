"""Payments that a person has to look at."""

from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.pagination import PageParams
from app.integrations.payments.sslcommerz.service import SSLCommerzGateway
from app.modules.notifications.services import events
from app.modules.payments.models import Payment, PaymentStatus
from app.modules.payments.repositories.refund_repository import RefundRepository
from app.modules.payments.services.settlement import apply_successful_payment
from app.modules.payments.services.verification_service import (
    REJECTED_BY_ADMIN,
    mismatch_reason,
)

# an online payment still pending after this long probably missed its callback
STALE_AFTER = timedelta(minutes=30)


class ReviewService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.refunds = RefundRepository(session)

    async def needing_attention(self, params: PageParams) -> tuple[list[Payment], int]:
        stale_before = datetime.now(UTC) - STALE_AFTER
        return await self.refunds.list_payments_needing_attention(
            params.offset, params.size, stale_before
        )

    async def review(
        self, payment_id: int, accept: bool, gateway: SSLCommerzGateway | None
    ) -> Payment:
        payment = await self.refunds.lock_payment(payment_id)
        if payment is None:
            raise NotFoundError("Payment not found")
        if payment.status != PaymentStatus.PROCESSING:
            raise ConflictError("Only a payment in processing can be reviewed")

        if not accept:
            payment.status = PaymentStatus.FAILED
            payment.validation_status = REJECTED_BY_ADMIN
            events.payment_rejected(self.session, payment)
        else:
            # amount ba currency na mille admin o accept korte parbe na
            if payment.validation_status != "risk_review" or not payment.validation_id:
                raise BusinessRuleError("Only a high risk payment can be accepted")
            if gateway is None:
                raise BusinessRuleError("The payment gateway is not configured")
            result = await gateway.validate(payment.validation_id)
            if not result.is_successful or mismatch_reason(payment, result):
                raise ConflictError("The gateway does not confirm this payment any more")
            payment.validation_status = result.status
            payment.gateway_transaction_id = result.bank_tran_id
            payment.method = result.card_type[:50] if result.card_type else None
            await apply_successful_payment(self.session, payment)

        await self.session.commit()
        await self.session.refresh(payment)
        return payment
