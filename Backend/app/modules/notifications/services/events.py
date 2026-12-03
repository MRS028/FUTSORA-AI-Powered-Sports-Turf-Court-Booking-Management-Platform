"""The messages the app sends, one function per event.

Every function only adds rows to the caller's session (no commit), so a message exists only
when the action it talks about was saved. Texts are short and say what happened and what to do.
"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.bookings.models import Booking, BookingStatus
from app.modules.courts.models import Court
from app.modules.notifications.services.notifier import notify, notify_staff
from app.modules.payments.models import Payment, Refund, RefundStatus
from app.modules.users.models import User
from app.modules.venues.models import Venue


def _money(value: Decimal) -> str:
    return f"BDT {value:,.2f}"


async def booking_label(session: AsyncSession, booking: Booking) -> str:
    """Example: Court A, Demo Arena, Mon 04 Jan 18:00-19:30."""
    statement = (
        select(Court.name, Venue.name)
        .join(Venue, Venue.id == Court.venue_id)
        .where(Court.id == booking.court_id)
    )
    row = (await session.execute(statement)).one()
    tz = get_settings().timezone
    start, end = booking.start_at.astimezone(tz), booking.end_at.astimezone(tz)
    return f"{row[0]}, {row[1]}, {start:%a %d %b %H:%M}-{end:%H:%M}"


async def _customer_name(session: AsyncSession, user_id: int) -> str:
    return await session.scalar(select(User.name).where(User.id == user_id)) or "A customer"


def _link(booking_id: int) -> str:
    return f"/bookings/{booking_id}"


# ---- bookings ----


async def booking_created(session: AsyncSession, booking: Booking, actor: User) -> None:
    label = await booking_label(session, booking)
    link = _link(booking.id)
    if booking.hold_expires_at is not None:
        until = booking.hold_expires_at.astimezone(get_settings().timezone)
        notify(
            session,
            booking.user_id,
            "booking",
            "Slot held for you",
            f"{label}. Pay the advance before {until:%H:%M} or the slot is released.",
            link,
        )
    elif actor.id != booking.user_id:
        notify(
            session,
            booking.user_id,
            "booking",
            "A booking was made for you",
            f"{label}. Booking #{booking.id}.",
            link,
        )
    name = await _customer_name(session, booking.user_id)
    await notify_staff(
        session,
        "booking",
        "New booking",
        f"{name} booked {label}. Booking #{booking.id}.",
        "/admin/bookings",
        skip_user_id=actor.id,
    )


async def booking_confirmed(session: AsyncSession, booking: Booking) -> None:
    label = await booking_label(session, booking)
    notify(
        session,
        booking.user_id,
        "booking",
        "Booking confirmed",
        f"{label} is confirmed. Your invoice is ready.",
        f"/bookings/{booking.id}/invoice",
    )


async def booking_cancelled(
    session: AsyncSession, booking: Booking, actor: User, by_customer: bool
) -> None:
    label = await booking_label(session, booking)
    link = _link(booking.id)
    paid = booking.advance_paid > 0
    if by_customer:
        text = f"You cancelled {label}."
        if paid:
            text += " The venue will review your refund according to its cancellation policy."
        notify(session, booking.user_id, "booking", "Booking cancelled", text, link, email=True)
        name = await _customer_name(session, booking.user_id)
        text = f"{name} cancelled {label}."
        if paid:
            text += f" {_money(booking.advance_paid)} was paid. Review the refund in Payments."
        await notify_staff(
            session,
            "booking",
            "Customer cancelled a booking",
            text,
            "/admin/payments" if paid else "/admin/bookings",
            skip_user_id=actor.id,
        )
    else:
        notify(
            session,
            booking.user_id,
            "booking",
            "Your booking was cancelled",
            f"The venue cancelled {label}. Please contact the venue if you have questions.",
            link,
            email=True,
        )


def hold_expired(session: AsyncSession, booking_id: int, user_id: int) -> None:
    notify(
        session,
        user_id,
        "booking",
        "Slot released",
        f"Booking #{booking_id} was not paid in time, so the slot was released.",
        _link(booking_id),
        email=True,
    )


# ---- payments ----


async def payment_received(session: AsyncSession, payment: Payment, booking: Booking) -> None:
    label = await booking_label(session, booking)
    notify(
        session,
        payment.user_id,
        "payment",
        "Payment received",
        f"We received {_money(payment.amount)} for {label}.",
        f"/bookings/{booking.id}/invoice",
        # the confirmation mail already carries the first payment and its invoice
        email=booking.status != BookingStatus.PENDING,
    )
    name = await _customer_name(session, payment.user_id)
    await notify_staff(
        session,
        "payment",
        "Payment received",
        f"{name} paid {_money(payment.amount)} for booking #{booking.id}.",
        "/admin/payments",
    )


async def payment_needs_refund(session: AsyncSession, payment: Payment) -> None:
    await notify_staff(
        session,
        "payment",
        "Payment needs a refund",
        f"{_money(payment.amount)} for booking #{payment.booking_id} arrived but cannot be "
        "kept (cancelled booking or paid twice). Refund it in Payments.",
        "/admin/payments",
        admins_only=True,
    )


async def payment_needs_review(session: AsyncSession, payment: Payment) -> None:
    await notify_staff(
        session,
        "payment",
        "Payment needs a look",
        f"Payment #{payment.id} ({_money(payment.amount)}) did not pass the automatic checks.",
        "/admin/payments",
        admins_only=True,
    )
    notify(
        session,
        payment.user_id,
        "payment",
        "Payment is being checked",
        f"Your payment of {_money(payment.amount)} is being checked. We will tell you the result.",
        _link(payment.booking_id),
        email=True,
    )


def payment_rejected(session: AsyncSession, payment: Payment) -> None:
    notify(
        session,
        payment.user_id,
        "payment",
        "Payment not accepted",
        f"Your payment of {_money(payment.amount)} was not accepted. Please try again.",
        _link(payment.booking_id),
        email=True,
    )


# ---- refunds ----

_REFUND_TEXT = {
    RefundStatus.REQUESTED: ("Refund requested", "Your refund of {amount} was requested."),
    RefundStatus.PROCESSING: (
        "Refund is on its way",
        "Your refund of {amount} was sent to the bank. It can take a few days.",
    ),
    RefundStatus.REFUNDED: ("Refund completed", "Your refund of {amount} is completed."),
    RefundStatus.FAILED: (
        "Refund failed",
        "The refund of {amount} did not go through. The venue will contact you.",
    ),
}


async def refund_changed(session: AsyncSession, refund: Refund, payment: Payment) -> None:
    title, text = _REFUND_TEXT.get(RefundStatus(refund.status), ("Refund update", "{amount}"))
    notify(
        session,
        payment.user_id,
        "refund",
        title,
        text.format(amount=_money(refund.amount)),
        _link(payment.booking_id),
        email=True,
    )
    if refund.status == RefundStatus.FAILED:
        await notify_staff(
            session,
            "refund",
            "Refund failed",
            f"Refund #{refund.id} ({_money(refund.amount)}) failed. Check it in Refunds.",
            "/admin/refunds",
            admins_only=True,
        )


# ---- memberships ----


def membership_granted(
    session: AsyncSession, user_id: int, venue_name: str, percent: Decimal
) -> None:
    notify(
        session,
        user_id,
        "membership",
        "Membership started",
        f"You now get {percent:g}% off at {venue_name}. The discount is applied automatically.",
        "/venues",
    )
