from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import paginate
from app.core.exceptions import NotFoundError
from app.core.pagination import PageParams
from app.modules.contact.models.contact_message import ContactMessage
from app.modules.contact.schemas.contact import ContactCreate
from app.modules.notifications.services.notifier import notify_staff
from app.modules.users.models import User


class ContactService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def submit(self, data: ContactCreate, user: User | None) -> ContactMessage:
        message = ContactMessage(
            name=data.name,
            email=data.email,
            subject=data.subject,
            message=data.message,
            user_id=user.id if user else None,
        )
        self.session.add(message)
        await self.session.flush()
        # the admins see it in the bell, in the same transaction as the message itself
        await notify_staff(
            self.session,
            "system",
            "New contact message",
            f"{data.name}: {data.subject}",
            "/admin/messages",
            admins_only=True,
        )
        await self.session.commit()
        return message

    async def list_messages(
        self, params: PageParams, status: str | None
    ) -> tuple[list[ContactMessage], int]:
        statement = select(ContactMessage).order_by(ContactMessage.id.desc())
        if status:
            statement = statement.where(ContactMessage.status == status)
        return await paginate(self.session, statement, params.offset, params.size)

    async def set_status(self, message_id: int, status: str) -> ContactMessage:
        message = await self.session.get(ContactMessage, message_id)
        if message is None:
            raise NotFoundError("Message not found")
        message.status = status
        await self.session.commit()
        await self.session.refresh(message)
        return message
