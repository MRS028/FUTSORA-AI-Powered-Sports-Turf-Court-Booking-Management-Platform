"""Small database helpers shared by services and repositories."""

from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError


async def paginate(
    session: AsyncSession, statement: Select, offset: int, limit: int
) -> tuple[list[Any], int]:
    """Return one page of rows and the total number of matching rows."""
    count = select(func.count()).select_from(statement.order_by(None).subquery())
    total = await session.scalar(count)
    rows = await session.scalars(statement.offset(offset).limit(limit))
    return list(rows), total or 0


async def commit_or_conflict(session: AsyncSession, message: str) -> None:
    """Commit, and turn a broken unique or exclusion constraint into HTTP 409."""
    try:
        await session.commit()
    except IntegrityError:
        # raw database error baire jabe na
        await session.rollback()
        raise ConflictError(message) from None
