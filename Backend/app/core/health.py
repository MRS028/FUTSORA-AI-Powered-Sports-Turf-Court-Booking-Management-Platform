"""Health endpoints used by Docker and by monitoring."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


class DatabaseUnavailableError(AppError):
    status_code = 503
    code = "DATABASE_UNAVAILABLE"
    default_message = "The database is not reachable"


@router.get("")
async def health() -> dict[str, str]:
    """The process is running."""
    return {"status": "ok"}


@router.get("/ready")
async def ready(session: Annotated[AsyncSession, Depends(get_db_session)]) -> dict[str, str]:
    """The process can also talk to the database."""
    try:
        await session.execute(text("SELECT 1"))
    except Exception as error:
        # connection error onek rokom hote pare, tai sob dhorchi ar log e rakhchi
        logger.warning("Database check failed: %s", type(error).__name__)
        raise DatabaseUnavailableError() from None
    return {"status": "ok", "database": "ok"}
