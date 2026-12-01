"""Password hashing and JWT access tokens."""

from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError

password_hasher = PasswordHasher()  # argon2id with the library's recommended settings


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def create_access_token(user_id: int, expires_in: timedelta | None = None) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    lifetime = expires_in or timedelta(minutes=settings.access_token_expire_minutes)
    # token e role rakhi na; role sobsomoy database theke asbe
    payload = {"sub": str(user_id), "iat": now, "exp": now + lifetime}
    return jwt.encode(
        payload, settings.jwt_secret_key.get_secret_value(), algorithm=settings.jwt_algorithm
    )


def decode_access_token(token: str) -> int:
    """Return the user id inside a valid token, otherwise raise UnauthorizedError."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],  # never trust the algorithm named in the token
            options={"require": ["sub", "iat", "exp"]},
        )
        return int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Your session has expired, please log in again") from None
    except (jwt.InvalidTokenError, ValueError):
        raise UnauthorizedError("Invalid access token") from None
