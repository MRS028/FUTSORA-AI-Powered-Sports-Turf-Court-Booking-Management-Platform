"""Starting online payments, recording offline ones and reading payment history."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, BusinessRuleError, ForbiddenError, NotFoundError
from app.core.pagination import PageParams
from app.integrations.payments.sslcommerz.schemas import CheckoutRequest
from app.integrations.payments.sslcommerz.service import SSLCommerzGateway
from app.modules.bookings.models import Booking, BookingStatus
from app.modules.bookings.repositories.booking_repository import BookingRepository
from app.modules.bookings.services.booking_service import is_staff
from app.modules.courts.repositories.court_repository import CourtRepository
from app.modules.payments.models import Payment, PaymentGateway, PaymentStatus, PaymentType
from app.modules.payments.repositories.payment_repository import (
    PaymentFilters,
    PaymentRepository,
)
from app.modules.payments.schemas.payment import (
    CheckoutResponse,
    InitializePaymentRequest,
    OfflinePaymentRequest,
)
from app.modules.payments.services.payment_rules import amount_due, check_online_amount
from app.modules.payments.services.settlement import apply_successful_payment, required_advance
from app.modules.users.models import User
from app.modules.users.repositories.user_repository import UserRepository
from app.modules.venues.repositories.venue_repository import VenueRepository

PAYABLE_STATUSES = (BookingStatus.PENDING, BookingStatus.CONFIRMED)


def new_transaction_id(prefix: str) -> str:
    # random, so nobody can guess another transaction; 30 characters at most
    return f"{prefix}{uuid.uuid4().hex}"[:30]


class PaymentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.payments = PaymentRepository(session)
        self.bookings = BookingRepository(session)
        self.users = UserRepository(session)
        self.courts = CourtRepository(session)
        self.venues = VenueRepository(session)

    async def initialize(
        self, actor: User, data: InitializePaymentRequest, gateway: SSLCommerzGateway
    ) -> CheckoutResponse:
        booking = await self._get_booking(actor, data.booking_id)
        self._check_payable(booking)

        advance = await required_advance(self.session, booking)
        amount = amount_due(data.payment_type, booking.total_price, booking.advance_paid, advance)
        check_online_amount(amount)

        customer = await self.users.get_by_id(booking.user_id)
        court = await self.courts.get(booking.court_id)
        assert customer is not None and court is not None
        venue = await self.venues.get(court.venue_id)
        assert venue is not None

        payment = Payment(
            booking_id=booking.id,
            user_id=booking.user_id,
            amount=amount,
            currency="BDT",
            payment_type=data.payment_type,
            gateway=PaymentGateway.SSLCOMMERZ,
            transaction_id=new_transaction_id("FT"),
            status=PaymentStatus.PENDING,
        )
        self.payments.add(payment)
        # saved before calling the gateway, so every attempt leaves a record
        await self.session.commit()

        try:
            checkout = await gateway.create_checkout(
                CheckoutRequest(
                    transaction_id=payment.transaction_id,
                    amount=amount,
                    currency=payment.currency,
                    product_name=f"Court booking #{booking.id}",
                    customer_name=customer.name,
                    customer_email=customer.email,
                    customer_phone=customer.phone,
                    address=venue.address,
                    city=venue.area,
                )
            )
        except AppError:
            payment.status = PaymentStatus.FAILED
            payment.validation_status = "session_not_created"
            await self.session.commit()
            raise

        payment.session_key = checkout.session_key
        await self.session.commit()
        return CheckoutResponse(
            payment_id=payment.id,
            transaction_id=payment.transaction_id,
            amount=payment.amount,
            currency=payment.currency,
            checkout_url=checkout.checkout_url,
        )

    async def record_offline(self, booking_id: int, data: OfflinePaymentRequest) -> Payment:
        """Staff and admin only; the controller checks the role."""
        await self.bookings.cancel_expired_holds()
        booking = await self.bookings.get_for_update(booking_id)
        if booking is None:
            raise NotFoundError("Booking not found")
        self._check_payable(booking)

        remaining = booking.total_price - booking.advance_paid
        if data.amount > remaining:
            raise BusinessRuleError(f"Only {remaining} BDT is left to pay for this booking")

        if booking.advance_paid > 0:
            payment_type = PaymentType.BALANCE
        elif data.amount == remaining:
            payment_type = PaymentType.FULL
        else:
            payment_type = PaymentType.ADVANCE

        payment = Payment(
            booking_id=booking.id,
            user_id=booking.user_id,
            amount=data.amount,
            currency="BDT",
            method=data.method,
            payment_type=payment_type,
            gateway=PaymentGateway.OFFLINE,
            transaction_id=new_transaction_id("OF"),
            status=PaymentStatus.PENDING,
        )
        self.payments.add(payment)
        await apply_successful_payment(self.session, payment)
        await self.session.commit()
        await self.session.refresh(payment)
        return payment

    async def get_payment(self, actor: User, payment_id: int) -> Payment:
        payment = await self.payments.get(payment_id)
        if payment is None:
            raise NotFoundError("Payment not found")
        if not is_staff(actor) and payment.user_id != actor.id:
            raise ForbiddenError("This payment belongs to another user")
        return payment

    async def list_payments(
        self, actor: User, params: PageParams, filters: PaymentFilters
    ) -> tuple[list[Payment], int]:
        if not is_staff(actor):
            filters = filters.model_copy(update={"user_id": actor.id})
        return await self.payments.list_payments(params.offset, params.size, filters)

    async def list_for_booking(
        self, actor: User, booking_id: int, params: PageParams
    ) -> tuple[list[Payment], int]:
        await self._get_booking(actor, booking_id)
        filters = PaymentFilters(booking_id=booking_id)
        return await self.payments.list_payments(params.offset, params.size, filters)

    async def _get_booking(self, actor: User, booking_id: int) -> Booking:
        await self.bookings.cancel_expired_holds()
        await self.session.commit()
        booking = await self.bookings.get(booking_id)
        if booking is None:
            raise NotFoundError("Booking not found")
        if not is_staff(actor) and booking.user_id != actor.id:
            raise ForbiddenError("This booking belongs to another user")
        return booking

    def _check_payable(self, booking: Booking) -> None:
        if booking.status not in PAYABLE_STATUSES:
            raise BusinessRuleError(f"A {booking.status} booking cannot be paid")
