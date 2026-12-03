"""Booking confirmation email.

A booking becomes confirmed in a few places (online payment, cash payment, staff action).
Each place calls queue_booking_confirmed(); the mail goes out only after the database commit
succeeded, so nobody gets a confirmation for a booking that was rolled back.
"""

import asyncio
import logging

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.database import get_session_factory
from app.integrations.email.mailer import send_email
from app.integrations.email.templates import booking_confirmed_email
from app.modules.auth.services.email_flow import frontend_base
from app.modules.bookings.models import Booking
from app.modules.bookings.services.invoice_render import (
    invoice_document,
    invoice_table,
    invoice_text,
)
from app.modules.bookings.services.invoice_service import InvoiceService
from app.modules.courts.models import Court
from app.modules.users.models import User
from app.modules.venues.models import Venue

logger = logging.getLogger(__name__)

PENDING_KEY = "confirmed_booking_ids"
_running: set[asyncio.Task[bool]] = set()  # keeps a reference so a task is not garbage collected


def queue_booking_confirmed(session: AsyncSession, booking_id: int) -> None:
    # AsyncSession.info is the info dict of the Session inside it, which the event below sees
    session.info.setdefault(PENDING_KEY, []).append(booking_id)


async def send_booking_confirmed(booking_id: int) -> bool:
    try:
        async with get_session_factory()() as session:
            booking = await session.get(Booking, booking_id)
            if booking is None:
                return False
            user = await session.get(User, booking.user_id)
            court = await session.get(Court, booking.court_id)
            venue = await session.get(Venue, court.venue_id) if court else None
            if user is None or court is None or venue is None:
                return False
            invoice = await InvoiceService(session).build(booking)
            base = frontend_base()
            subject, text, html = booking_confirmed_email(
                user.name,
                booking.id,
                invoice_text(invoice),
                invoice_table(invoice),
                f"{base}/bookings/{booking.id}",
                f"{base}/bookings/{booking.id}/invoice",
            )
            attachment = (f"invoice-{invoice.invoice_number}.html", invoice_document(invoice))
            to = user.email
        return await send_email(to, subject, text, html, [attachment])
    except Exception:  # noqa: BLE001 - a mail problem must never reach the payment flow
        logger.exception("Could not send the confirmation of booking %s", booking_id)
        return False


@event.listens_for(Session, "after_commit")
def _send_after_commit(session: Session) -> None:
    ids = session.info.pop(PENDING_KEY, [])
    if not ids:
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return  # no event loop (a script), nothing to send from
    for booking_id in dict.fromkeys(ids):  # once per booking
        task = loop.create_task(send_booking_confirmed(booking_id))
        _running.add(task)
        task.add_done_callback(_running.discard)


@event.listens_for(Session, "after_soft_rollback")
def _forget_after_rollback(session: Session, previous_transaction: object) -> None:
    session.info.pop(PENDING_KEY, None)
