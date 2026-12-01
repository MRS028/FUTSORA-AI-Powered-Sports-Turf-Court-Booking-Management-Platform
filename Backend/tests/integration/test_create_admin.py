import pytest

from app.core.exceptions import ConflictError
from app.core.security import verify_password
from app.modules.auth.schemas.auth import RegisterRequest
from scripts.create_admin import create_admin, promote_to_admin

DATA = RegisterRequest(
    name="Owner", email="owner@example.com", phone="01700000000", password="test-password-123"
)


async def test_create_admin_hashes_password_and_sets_role(session_factory):
    async with session_factory() as session:
        user = await create_admin(session, DATA)

    assert user.role == "admin"
    assert verify_password("test-password-123", user.password_hash)


async def test_create_admin_refuses_existing_email(session_factory, create_user):
    await create_user("owner@example.com")

    async with session_factory() as session:
        with pytest.raises(ConflictError):
            await create_admin(session, DATA)


async def test_promote_existing_user(session_factory, create_user):
    await create_user("player@example.com")

    async with session_factory() as session:
        promoted = await promote_to_admin(session, "PLAYER@example.com")
        missing = await promote_to_admin(session, "nobody@example.com")

    assert promoted is not None and promoted.role == "admin"
    assert missing is None
