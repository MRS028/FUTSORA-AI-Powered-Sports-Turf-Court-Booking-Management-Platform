"""User management rules for admins."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.pagination import PageParams
from app.modules.users.models import User, UserRole
from app.modules.users.repositories.user_repository import UserRepository
from app.modules.users.schemas.user import UserUpdateRequest


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def list_users(
        self,
        params: PageParams,
        role: UserRole | None,
        is_active: bool | None,
        search: str | None,
        ids: list[int] | None = None,
    ) -> tuple[list[User], int]:
        return await self.users.list_users(
            params.offset, params.size, role, is_active, search, ids
        )

    async def get_user(self, user_id: int) -> User:
        user = await self.users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        return user

    async def update_user(self, admin: User, user_id: int, data: UserUpdateRequest) -> User:
        # admin nijeke demote ba deactivate korle system e kono admin nao thakte pare
        if admin.id == user_id:
            raise BusinessRuleError("You cannot change your own role or active status")

        user = await self.get_user(user_id)
        if data.role is not None:
            user.role = data.role
        if data.is_active is not None:
            user.is_active = data.is_active

        await self.session.commit()
        await self.session.refresh(user)
        return user
