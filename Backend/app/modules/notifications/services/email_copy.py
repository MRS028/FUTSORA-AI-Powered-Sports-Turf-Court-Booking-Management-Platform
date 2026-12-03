"""Email copy of the notifications that matter (money, cancellations).

notify(..., email=True) only remembers the message in the session. The mail goes out after the
database commit succeeded, from its own task, so a rolled back action never sends a mail and a
mail problem never reaches the action.
"""

import asyncio
import logging

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.core.database import get_session_factory
from app.integrations.email.mailer import send_email
from app.integrations.email.templates import notification_email
from app.modules.app_settings.services.runtime_settings import RuntimeSettings
from app.modules.auth.services.email_flow import frontend_base
from app.modules.users.models import User

logger = logging.getLogger(__name__)

PENDING_KEY = "notification_emails"
_running: set[asyncio.Task[bool]] = set()  # keeps a reference so a task is not garbage collected


def queue_email(session: Session, user_id: int, title: str, body: str, link: str | None) -> None:
    session.info.setdefault(PENDING_KEY, []).append((user_id, title, body, link))


async def send_copy(user_id: int, title: str, body: str, link: str | None) -> bool:
    try:
        async with get_session_factory()() as session:
            if not (await RuntimeSettings.load(session)).get("email_notifications"):
                return False
            user = await session.get(User, user_id)
            if user is None or not user.is_active:
                return False
            name, to = user.name, user.email
        full_link = f"{frontend_base()}{link}" if link else None
        subject, text, html = notification_email(name, title, body, full_link)
        return await send_email(to, subject, text, html)
    except Exception:  # noqa: BLE001 - a mail problem must never reach the action
        logger.exception("Could not send the email copy of a notification to user %s", user_id)
        return False


@event.listens_for(Session, "after_commit")
def _send_after_commit(session: Session) -> None:
    pending = session.info.pop(PENDING_KEY, [])
    if not pending:
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return  # a script without an event loop
    for user_id, title, body, link in pending:
        task = loop.create_task(send_copy(user_id, title, body, link))
        _running.add(task)
        task.add_done_callback(_running.discard)


@event.listens_for(Session, "after_soft_rollback")
def _forget_after_rollback(session: Session, previous_transaction: object) -> None:
    session.info.pop(PENDING_KEY, None)
