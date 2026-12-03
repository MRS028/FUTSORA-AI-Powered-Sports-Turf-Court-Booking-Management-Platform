"""A rate limiter that keeps the recent requests of each key in the database.

It protects login from password guessing and chat from running up the LLM bill. The counters
live in PostgreSQL, so they survive a restart and are shared by every worker and server.
Each check commits at once, so a request that fails later still counts.
"""

import random
from datetime import datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import BigInteger, DateTime, Index, String, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.dependencies import DbSession
from app.core.exceptions import RateLimitedError

LONGEST_WINDOW = 3600  # the longest window we use is one hour
CLEANUP_CHANCE = 0.01  # now and then, remove the old rows of every key


class RateLimitHit(Base):
    __tablename__ = "rate_limit_hits"
    __table_args__ = (Index("ix_rate_limit_hits_key_time", "key", "hit_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    key: Mapped[str] = mapped_column(String(200))
    hit_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RateLimiter:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def check(self, key: str, limit: int, window_seconds: int) -> None:
        """Count one request for the key, or raise RateLimitedError if it is over the limit."""
        key = key[:200]
        # one request at a time per key, so two parallel requests cannot both pass the limit
        await self.session.execute(select(func.pg_advisory_xact_lock(func.hashtext(key))))

        # the database clock is used everywhere, so servers with different clocks agree
        cutoff = func.now() - func.make_interval(0, 0, 0, 0, 0, 0, window_seconds)
        await self.session.execute(
            delete(RateLimitHit).where(RateLimitHit.key == key, RateLimitHit.hit_at <= cutoff)
        )
        recent = (
            await self.session.execute(
                select(
                    func.count(), func.extract("epoch", func.now() - func.min(RateLimitHit.hit_at))
                ).where(RateLimitHit.key == key)
            )
        ).one()
        count, oldest_age = recent[0], recent[1]
        if count >= limit:
            await self.session.commit()  # releases the lock
            raise RateLimitedError(retry_after=int(window_seconds - float(oldest_age or 0)) + 1)

        self.session.add(RateLimitHit(key=key))
        if random.random() < CLEANUP_CHANCE:  # noqa: S311 - not a security use of random
            await self.session.execute(
                delete(RateLimitHit).where(
                    RateLimitHit.hit_at
                    <= func.now() - func.make_interval(0, 0, 0, 0, 0, 0, LONGEST_WINDOW)
                )
            )
        await self.session.commit()


def get_rate_limiter(session: DbSession) -> RateLimiter:
    return RateLimiter(session)


def client_ip(request: Request) -> str:
    # X-Forwarded-For ke nijera biswas kori na, keu mithya likhte pare.
    # Proxy'r pichone uvicorn --proxy-headers diye chalale ei value ta thik hoy.
    return request.client.host if request.client else "unknown"


RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]
