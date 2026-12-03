"""Shared FastAPI dependencies: database session and the logged in user."""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.modules.users.models import User, UserRole
from app.modules.users.repositories.user_repository import UserRepository

# auto_error=False: we raise our own error so the response format stays the same
bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[AsyncSession, Depends(get_db_session)]


async def get_current_user(
    session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    if credentials is None:
        raise UnauthorizedError()

    user_id = decode_access_token(credentials.credentials)
    # protita request e database theke user ani, tai deactivate korle sathe sathe kaj kore
    user = await UserRepository(session).get_by_id(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("This account is not available")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_optional_user(
    session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User | None:
    """For public routes that behave better for a logged in user (no token means a guest)."""
    if credentials is None:
        return None
    return await get_current_user(session, credentials)


OptionalUser = Annotated[User | None, Depends(get_optional_user)]


def require_role(*roles: UserRole) -> Callable[..., Awaitable[User]]:
    """Allow only the given roles. Use as: Depends(require_role(UserRole.ADMIN))."""

    async def check_role(user: CurrentUser) -> User:
        if user.role not in roles:
            raise ForbiddenError()
        return user

    return check_role


AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
# for routes that only need the check: dependencies=ADMIN_ONLY
ADMIN_ONLY = [Depends(require_role(UserRole.ADMIN))]
StaffUser = Annotated[User, Depends(require_role(UserRole.ADMIN, UserRole.STAFF))]
