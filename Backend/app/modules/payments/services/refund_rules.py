"""How much may be given back. Pure functions; the values come from the venue policy."""

from datetime import datetime, timedelta
from decimal import Decimal

from app.modules.bookings.services.price_calculator import percent_of


def policy_refund(
    paid: Decimal,
    refund_percent: Decimal,
    window_hours: int,
    start_at: datetime,
    cancelled_at: datetime,
) -> Decimal:
    """Refund for a cancelled booking according to the venue's own rules."""
    # window er vitore (deri kore) cancel korle policy onujayi kichu ferot nei
    if cancelled_at > start_at - timedelta(hours=window_hours):
        return Decimal("0.00")
    return percent_of(paid, refund_percent)


def excess_payment(paid_total: Decimal, booking_price: Decimal, payment_amount: Decimal) -> Decimal:
    """How much of one payment is more than the booking costs (e.g. paid twice)."""
    excess = max(paid_total - booking_price, Decimal("0.00"))
    return min(excess, payment_amount)
