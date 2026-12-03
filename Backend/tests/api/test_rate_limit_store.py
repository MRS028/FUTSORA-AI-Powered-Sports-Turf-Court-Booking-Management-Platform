import pytest
from sqlalchemy import text

from app.core.exceptions import RateLimitedError
from app.core.rate_limit import RateLimiter


async def hit(session_factory, key: str, limit: int = 2, window: int = 60) -> None:
    # a new session and a new limiter each time, like separate requests (or separate servers)
    async with session_factory() as session:
        await RateLimiter(session).check(key, limit, window)


async def test_the_count_is_shared_between_requests_and_servers(session_factory):
    await hit(session_factory, "t:shared")
    await hit(session_factory, "t:shared")

    with pytest.raises(RateLimitedError) as error:
        await hit(session_factory, "t:shared")

    assert 1 <= error.value.retry_after <= 61


async def test_each_key_has_its_own_count(session_factory):
    await hit(session_factory, "t:one", limit=1)
    await hit(session_factory, "t:two", limit=1)  # another key, still allowed

    with pytest.raises(RateLimitedError):
        await hit(session_factory, "t:one", limit=1)


async def test_old_hits_stop_counting(session_factory):
    await hit(session_factory, "t:old", limit=1, window=60)
    async with session_factory() as session:
        await session.execute(
            text("UPDATE rate_limit_hits SET hit_at = now() - interval '2 minutes'")
        )
        await session.commit()

    await hit(session_factory, "t:old", limit=1, window=60)  # does not raise
