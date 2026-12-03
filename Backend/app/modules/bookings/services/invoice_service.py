"""Builds the invoice of a booking from what is stored: the booking, its venue and its payments.

The same data is used by the invoice page and by the confirmation email.
"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.bookings.models import Booking, BookingStatus
from app.modules.bookings.schemas.invoice import InvoiceParty, InvoicePayment, InvoiceResponse
from app.modules.courts.models import Court
from app.modules.payments.models import Payment, PaymentStatus, Refund, RefundStatus
from app.modules.users.models import User
from app.modules.venues.models import Venue

COUNTED = (PaymentStatus.PAID, PaymentStatus.PARTIALLY_REFUNDED, PaymentStatus.REFUNDED)


def invoice_number(booking_id: int) -> str:
    return f"INV-{booking_id:06d}"


class InvoiceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def build(self, booking: Booking) -> InvoiceResponse:
        customer = await self.session.get(User, booking.user_id)
        court = await self.session.get(Court, booking.court_id)
        assert customer is not None and court is not None  # foreign keys guarantee them
        venue = await self.session.get(Venue, court.venue_id)
        assert venue is not None

        payments = list(
            await self.session.scalars(
                select(Payment)
                .where(Payment.booking_id == booking.id, Payment.status.in_(COUNTED))
                .order_by(Payment.paid_at, Payment.id)
            )
        )
        refunds = list(
            await self.session.scalars(
                select(Refund.amount)
                .join(Payment, Payment.id == Refund.payment_id)
                .where(Payment.booking_id == booking.id, Refund.status == RefundStatus.REFUNDED)
            )
        )
        refunded_total = sum(refunds, Decimal("0.00"))

        minutes = int((booking.end_at - booking.start_at).total_seconds() // 60)
        due = Decimal("0.00")
        if booking.status != BookingStatus.CANCELLED:
            due = max(booking.total_price - booking.advance_paid, Decimal("0.00"))

        return InvoiceResponse(
            invoice_number=invoice_number(booking.id),
            issued_at=booking.created_at,
            booking_id=booking.id,
            booking_status=booking.status,
            customer=InvoiceParty(name=customer.name, email=customer.email, phone=customer.phone),
            venue=InvoiceParty(
                name=venue.name, phone=venue.phone, address=f"{venue.address}, {venue.area}"
            ),
            court=court.name,
            sport=str(court.sport_type),
            start_at=booking.start_at,
            end_at=booking.end_at,
            slots=max(minutes // venue.slot_minutes, 1),
            slot_minutes=venue.slot_minutes,
            total_price=booking.total_price,
            amount_paid=booking.advance_paid,
            refunded=refunded_total,
            balance_due=due,
            payments=[
                InvoicePayment(
                    paid_at=payment.paid_at,
                    payment_type=payment.payment_type,
                    method=payment.method or payment.gateway,
                    reference=payment.transaction_id,
                    amount=payment.amount,
                    status=payment.status,
                )
                for payment in payments
            ],
        )
