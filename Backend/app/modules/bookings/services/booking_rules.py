"""Which status changes and cancellations are allowed."""

from datetime import datetime, timedelta

from app.core.exceptions import BusinessRuleError, ConflictError
from app.modules.bookings.models import BookingStatus
from app.modules.users.models import UserRole

ALLOWED_TRANSITIONS: dict[BookingStatus, set[BookingStatus]] = {
    BookingStatus.PENDING: {BookingStatus.CONFIRMED, BookingStatus.CANCELLED},
    BookingStatus.CONFIRMED: {
        BookingStatus.COMPLETED,
        BookingStatus.CANCELLED,
        BookingStatus.NO_SHOW,
    },
    # completed, cancelled and no_show are final
}


def check_transition(current: str, new: BookingStatus) -> None:
    if new not in ALLOWED_TRANSITIONS.get(BookingStatus(current), set()):
        raise ConflictError(
            f"A {current} booking cannot become {new.value}", code="INVALID_STATUS_TRANSITION"
        )


def check_status_timing(
    new: BookingStatus, start_at: datetime, end_at: datetime, now: datetime
) -> None:
    if new == BookingStatus.COMPLETED and now < end_at:
        raise BusinessRuleError("A booking can be completed only after it has ended")
    if new == BookingStatus.NO_SHOW and now < start_at:
        raise BusinessRuleError("A booking can be marked as no show only after it has started")


def check_cancellation_allowed(
    role: str, status: str, start_at: datetime, window_hours: int, now: datetime
) -> None:
    """Admin may always cancel. Players and staff follow the venue's cancellation window."""
    check_transition(status, BookingStatus.CANCELLED)
    if role == UserRole.ADMIN:
        return
    if now >= start_at:
        raise BusinessRuleError("A booking that has already started cannot be cancelled")
    # unpaid (pending) booking je kono somoy cancel kora jay
    if status == BookingStatus.CONFIRMED and now > start_at - timedelta(hours=window_hours):
        raise BusinessRuleError(
            f"Confirmed bookings must be cancelled at least {window_hours} hours before the start"
        )
