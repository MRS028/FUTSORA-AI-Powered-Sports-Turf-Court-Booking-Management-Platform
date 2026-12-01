import pytest

from app.core.dependencies import require_role
from app.core.exceptions import ForbiddenError
from app.modules.users.models import User, UserRole


@pytest.mark.parametrize("role", [UserRole.ADMIN, UserRole.STAFF])
async def test_allowed_roles_pass(role):
    check = require_role(UserRole.ADMIN, UserRole.STAFF)
    user = User(role=role)

    assert await check(user) is user


async def test_other_roles_are_forbidden():
    check = require_role(UserRole.ADMIN)

    with pytest.raises(ForbiddenError):
        await check(User(role=UserRole.STAFF))
