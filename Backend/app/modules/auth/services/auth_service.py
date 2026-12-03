"""Registration and login rules."""

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.exceptions import (
    BadRequestError,
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    UnauthorizedError,
)
from app.core.security import (
    create_access_token,
    decode_email_token,
    hash_password,
    verify_password,
)
from app.modules.app_settings.services.runtime_settings import RuntimeSettings
from app.modules.auth.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdate,
    RegisterRequest,
    TokenResponse,
)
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
        if not (await RuntimeSettings.load(self.session)).get("registration_open"):
            raise ForbiddenError("New sign ups are closed right now", code="REGISTRATION_CLOSED")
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

        # only after the password is right, so this never tells a stranger that an email exists
        if user.email_verified_at is None:
            raise ForbiddenError(
                "Please confirm your email first. We sent you a link when you registered.",
                code="EMAIL_NOT_VERIFIED",
            )

        return TokenResponse(
            access_token=create_access_token(user.id),
            expires_in=get_settings().access_token_expire_minutes * 60,
        )

    async def verify_email(self, token: str) -> User:
        try:
            user_id, email = decode_email_token(token)
        except ValueError:
            raise BadRequestError(
                "This link is invalid or has expired. Ask for a new one.",
                code="INVALID_VERIFICATION_LINK",
            ) from None
        user = await self.users.get_by_id(user_id)
        # the link only works for the email it was made for
        if user is None or user.email != email:
            raise BadRequestError(
                "This link is invalid or has expired. Ask for a new one.",
                code="INVALID_VERIFICATION_LINK",
            )
        if user.email_verified_at is None:
            user.email_verified_at = datetime.now(UTC)
            await self.session.commit()
            await self.session.refresh(user)
        return user

    async def find_unverified(self, email: str) -> User | None:
        """The user a new verification email should go to, or None (the caller says nothing)."""
        user = await self.users.get_by_email(email.strip().lower())
        if user is None or not user.is_active or user.email_verified_at is not None:
            return None
        return user

    async def update_profile(self, user: User, data: ProfileUpdate) -> User:
        for field, value in data.model_dump(exclude_unset=True).items():
            if field == "avatar_url":
                value = value or None  # an empty text removes the photo
            setattr(user, field, value)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def change_password(self, user: User, data: ChangePasswordRequest) -> None:
        if not await run_in_threadpool(verify_password, data.current_password, user.password_hash):
            raise BusinessRuleError("The current password is not correct")
        if data.new_password == data.current_password:
            raise BusinessRuleError("Choose a password you have not used just now")
        user.password_hash = await run_in_threadpool(hash_password, data.new_password)
        await self.session.commit()
