from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_is_hashed_with_argon2_and_can_be_verified():
    password_hash = hash_password("correct-password")

    assert password_hash.startswith("$argon2id$")
    assert "correct-password" not in password_hash
    assert verify_password("correct-password", password_hash)
    assert not verify_password("wrong-password", password_hash)


def test_broken_hash_is_not_accepted():
    assert not verify_password("anything", "not-a-hash")


def test_token_returns_the_user_id_and_carries_no_role():
    token = create_access_token(42)

    assert decode_access_token(token) == 42
    assert "role" not in jwt.decode(token, options={"verify_signature": False})


def test_expired_token_is_rejected():
    token = create_access_token(42, expires_in=timedelta(seconds=-1))

    with pytest.raises(UnauthorizedError, match="expired"):
        decode_access_token(token)


@pytest.mark.parametrize(
    "token",
    [
        "not-a-token",
        # signed with a different secret
        jwt.encode(
            {"sub": "1", "iat": datetime.now(UTC), "exp": datetime.now(UTC) + timedelta(hours=1)},
            "another-secret-key-that-is-long-enough-123",
            algorithm="HS256",
        ),
        # unsigned token
        jwt.encode({"sub": "1"}, None, algorithm="none"),
    ],
)
def test_invalid_token_is_rejected(token):
    with pytest.raises(UnauthorizedError):
        decode_access_token(token)
