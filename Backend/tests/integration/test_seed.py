from sqlalchemy import func, select

from app.core.security import verify_password
from app.modules.courts.models import Court, PriceRule
from app.modules.users.models import User
from scripts.seed import seed


async def count(session, model) -> int:
    return await session.scalar(select(func.count()).select_from(model))


async def test_seed_can_run_twice_without_duplicates(session_factory):
    async with session_factory() as session:
        first = await seed(session, "demo-password-123")
        second = await seed(session, "demo-password-123")

        assert first == {"venues": 2, "courts": 5, "users": 3, "memberships": 1}
        assert second == {"venues": 0, "courts": 0, "users": 0, "memberships": 0}
        assert await count(session, Court) == 5
        assert await count(session, PriceRule) == 10

        user = await session.scalar(select(User).where(User.role == "admin"))
        assert verify_password("demo-password-123", user.password_hash)


async def test_seed_without_password_creates_no_accounts(session_factory):
    async with session_factory() as session:
        created = await seed(session, None)

        assert created["venues"] == 2
        assert await count(session, User) == 0
