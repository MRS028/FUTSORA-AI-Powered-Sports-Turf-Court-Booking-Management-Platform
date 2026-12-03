"""What a user can do with their own notifications. Nobody sees another user's."""

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import paginate
from app.core.exceptions import NotFoundError
from app.core.pagination import PageParams
from app.modules.notifications.models import Notification


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for(
        self, user_id: int, params: PageParams, unread_only: bool
    ) -> tuple[list[Notification], int]:
        statement = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.id.desc())
        )
        if unread_only:
            statement = statement.where(Notification.read_at.is_(None))
        return await paginate(self.session, statement, params.offset, params.size)

    async def unread_count(self, user_id: int) -> int:
        statement = select(func.count()).where(
            Notification.user_id == user_id, Notification.read_at.is_(None)
        )
        return await self.session.scalar(statement) or 0

    async def mark_read(self, user_id: int, notification_id: int) -> Notification:
        # a notification of another user looks the same as a missing one
        statement = select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user_id
        )
        notification = await self.session.scalar(statement)
        if notification is None:
            raise NotFoundError("Notification not found")
        if notification.read_at is None:
            notification.read_at = func.now()
            await self.session.commit()
            await self.session.refresh(notification)
        return notification

    async def mark_all_read(self, user_id: int) -> None:
        statement = (
            update(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
            .values(read_at=func.now())
        )
        await self.session.execute(statement)
        await self.session.commit()
