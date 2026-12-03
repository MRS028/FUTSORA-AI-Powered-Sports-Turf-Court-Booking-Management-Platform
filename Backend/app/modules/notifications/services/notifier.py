"""Creates notifications. The row joins the caller's transaction, so a notification exists
only if the action it talks about was really saved (no commit here)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import Notification
from app.modules.notifications.services.email_copy import queue_email
from app.modules.users.models import User, UserRole

TITLE_MAX = 120
BODY_MAX = 500


def notify(
    session: AsyncSession,
    user_id: int,
    kind: str,
    title: str,
    body: str,
    link: str | None = None,
    *,
    email: bool = False,
) -> None:
    session.add(
        Notification(
            user_id=user_id, kind=kind, title=title[:TITLE_MAX], body=body[:BODY_MAX], link=link
        )
    )
    if email:
        queue_email(session.sync_session, user_id, title[:TITLE_MAX], body[:BODY_MAX], link)


async def notify_staff(
    session: AsyncSession,
    kind: str,
    title: str,
    body: str,
    link: str | None = None,
    *,
    admins_only: bool = False,
    skip_user_id: int | None = None,
) -> None:
    """Tell every active admin (and staff), except the person who did the action."""
    roles = [UserRole.ADMIN] if admins_only else [UserRole.ADMIN, UserRole.STAFF]
    statement = select(User.id).where(User.role.in_(roles), User.is_active.is_(True))
    for user_id in await session.scalars(statement):
        if user_id != skip_user_id:
            notify(session, user_id, kind, title, body, link)
