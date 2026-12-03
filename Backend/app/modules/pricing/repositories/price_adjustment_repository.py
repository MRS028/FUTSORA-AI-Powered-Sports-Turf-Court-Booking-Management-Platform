"""Database queries for price adjustments."""

from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import paginate
from app.modules.pricing.models import PriceAdjustment


class PriceAdjustmentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, adjustment_id: int) -> PriceAdjustment | None:
        return await self.session.get(PriceAdjustment, adjustment_id)

    async def find_active(
        self, venue_id: int, court_id: int, first_day: date, last_day: date
    ) -> list[PriceAdjustment]:
        """Active adjustments of this court (or of its whole venue) touching these days."""
        statement = select(PriceAdjustment).where(
            PriceAdjustment.venue_id == venue_id,
            PriceAdjustment.is_active.is_(True),
            or_(PriceAdjustment.court_id.is_(None), PriceAdjustment.court_id == court_id),
            PriceAdjustment.valid_from <= last_day,
            PriceAdjustment.valid_to >= first_day,
        )
        return list(await self.session.scalars(statement))

    async def list_adjustments(
        self, offset: int, limit: int, venue_id: int | None = None
    ) -> tuple[list[PriceAdjustment], int]:
        statement = select(PriceAdjustment).order_by(PriceAdjustment.valid_from.desc())
        if venue_id is not None:
            statement = statement.where(PriceAdjustment.venue_id == venue_id)
        return await paginate(self.session, statement, offset, limit)

    def add(self, adjustment: PriceAdjustment) -> None:
        self.session.add(adjustment)

    async def delete(self, adjustment: PriceAdjustment) -> None:
        await self.session.delete(adjustment)
