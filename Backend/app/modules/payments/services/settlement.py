"""What happens to a booking when money is received (online or offline)."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.bookings.models import Booking, BookingStatus
from app.modules.bookings.repositories.booking_repository import BookingRepository
from app.modules.bookings.services.notifications import queue_booking_confirmed
from app.modules.bookings.services.price_calculator import percent_of
from app.modules.courts.repositories.court_repository import CourtRepository
from app.modules.notifications.services import events
from app.modules.payments.models import Payment, PaymentStatus
from app.modules.venues.repositories.venue_repository import VenueRepository

NEEDS_REFUND = "needs_refund"


async def required_advance(session: AsyncSession, booking: Booking) -> Decimal:
    court = await CourtRepository(session).get(booking.court_id)
    assert court is not None
    policy = await VenueRepository(session).get_policy(court.venue_id)
    # policy na thakle puro taka tai advance dhora hoy
    if policy is None:
        return booking.total_price
    return percent_of(booking.total_price, policy.advance_percent)


async def apply_successful_payment(session: AsyncSession, payment: Payment) -> None:
    """Mark the payment paid and update its booking. The caller commits."""
    booking = await BookingRepository(session).get_for_update(payment.booking_id)
    assert booking is not None

    payment.status = PaymentStatus.PAID
    payment.paid_at = datetime.now(UTC)

    new_total_paid = booking.advance_paid + payment.amount
    # money for a cancelled booking, or more than its price, has to be given back
    if booking.status == BookingStatus.CANCELLED or new_total_paid > booking.total_price:
        payment.validation_status = NEEDS_REFUND
        await events.payment_needs_refund(session, payment)
    booking.advance_paid = min(new_total_paid, booking.total_price)

    await events.payment_received(session, payment, booking)

    # a pending booking is confirmed once the required advance is paid
    if booking.status != BookingStatus.PENDING:
        return
    if booking.advance_paid >= await required_advance(session, booking):
        booking.status = BookingStatus.CONFIRMED
        booking.hold_expires_at = None
        queue_booking_confirmed(session, booking.id)
        await events.booking_confirmed(session, booking)
