"""Registration and login rules."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.modules.users.models import User, UserRole
from app.modules.users.repositories.user_repository import UserRepository

# Unknown email holeo ekta hash verify kori, jate response time dekhe
# bujha na jay kon email registered ache.
DUMMY_PASSWORD_HASH = hash_password("dummy-password-for-timing")

DUPLICATE_EMAIL_MESSAGE = "An account with this email already exists"


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def register(self, data: RegisterRequest) -> User:
        if await self.users.get_by_email(data.email):
            raise ConflictError(DUPLICATE_EMAIL_MESSAGE)

        # hashing is CPU heavy, so it runs in a thread and does not block other requests
        password_hash = await run_in_threadpool(hash_password, data.password)
        user = User(
            name=data.name,
            email=data.email,
            phone=data.phone,
            password_hash=password_hash,
            role=UserRole.PLAYER,  # registration can only create players
        )
        self.users.add(user)
        try:
            await self.session.commit()
        except IntegrityError:
            # two requests with the same email arrived together
            await self.session.rollback()
            raise ConflictError(DUPLICATE_EMAIL_MESSAGE) from None

        await self.session.refresh(user)
        return user

    async def login(self, data: LoginRequest) -> TokenResponse:
        user = await self.users.get_by_email(data.email)
        password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
        password_ok = await run_in_threadpool(verify_password, data.password, password_hash)

        # same message for every failure, so nothing about the account is revealed
        if user is None or not password_ok or not user.is_active:
            raise UnauthorizedError("Incorrect email or password")

        return TokenResponse(
            access_token=create_access_token(user.id),
            expires_in=get_settings().access_token_expire_minutes * 60,
        )
