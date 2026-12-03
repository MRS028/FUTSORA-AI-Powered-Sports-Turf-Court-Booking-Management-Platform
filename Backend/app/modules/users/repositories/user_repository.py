"""Database queries for users."""

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import paginate
from app.modules.users.models import User, UserRole


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        return await self.session.scalar(select(User).where(User.email == email))

    def add(self, user: User) -> None:
        self.session.add(user)

    async def list_users(
        self,
        offset: int,
        limit: int,
        role: UserRole | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        ids: list[int] | None = None,
    ) -> tuple[list[User], int]:
        filters: list[ColumnElement[bool]] = []
        if ids:
            filters.append(User.id.in_(ids))
        if role is not None:
            filters.append(User.role == role)
        if is_active is not None:
            filters.append(User.is_active == is_active)
        if search:
            # autoescape: "%" or "_" typed by the user is matched literally
            filters.append(
                or_(
                    User.name.icontains(search, autoescape=True),
                    User.email.icontains(search, autoescape=True),
                    User.phone.icontains(search, autoescape=True),
                )
            )

        statement = select(User).where(*filters).order_by(User.id)
        return await paginate(self.session, statement, offset, limit)
