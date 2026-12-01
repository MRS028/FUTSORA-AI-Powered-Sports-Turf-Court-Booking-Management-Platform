"""Database queries for courts and price rules."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager, selectinload

from app.core.db_utils import paginate
from app.modules.courts.models import Court, PriceRule
from app.modules.courts.schemas.court import CourtFilters
from app.modules.venues.models import Venue


class CourtRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, court_id: int) -> Court | None:
        return await self.session.get(Court, court_id)

    async def get_for_update(self, court_id: int) -> Court | None:
        # row lock: ek court er price rule duijon eksathe bodlate parbe na
        return await self.session.get(Court, court_id, with_for_update=True)

    async def get_active(self, court_id: int) -> Court | None:
        """A court that players may see: the court and its venue are both active."""
        statement = (
            select(Court).join(Venue).where(Court.id == court_id, Court.is_active, Venue.is_active)
        )
        return await self.session.scalar(statement)

    async def get_with_pricing(self, court_id: int) -> Court | None:
        """An active court together with everything needed to price and book it."""
        statement = (
            select(Court)
            .join(Court.venue)
            .where(Court.id == court_id, Court.is_active, Venue.is_active)
            .options(
                contains_eager(Court.venue).selectinload(Venue.policy),
                selectinload(Court.price_rules),
            )
        )
        return await self.session.scalar(statement)

    async def list_courts(
        self, offset: int, limit: int, filters: CourtFilters, active_only: bool
    ) -> tuple[list[Court], int]:
        statement = select(Court).order_by(Court.id)
        if active_only:
            statement = statement.join(Venue).where(Court.is_active, Venue.is_active)
        if filters.venue_id is not None:
            statement = statement.where(Court.venue_id == filters.venue_id)
        if filters.sport_type is not None:
            statement = statement.where(Court.sport_type == filters.sport_type)
        if filters.min_price is not None:
            statement = statement.where(Court.base_price >= filters.min_price)
        if filters.max_price is not None:
            statement = statement.where(Court.base_price <= filters.max_price)
        if filters.search:
            statement = statement.where(Court.name.icontains(filters.search, autoescape=True))
        return await paginate(self.session, statement, offset, limit)

    async def get_price_rule(self, rule_id: int) -> PriceRule | None:
        return await self.session.get(PriceRule, rule_id)

    async def list_price_rules(self, court_id: int) -> list[PriceRule]:
        statement = (
            select(PriceRule)
            .where(PriceRule.court_id == court_id)
            .order_by(PriceRule.day_type, PriceRule.start_time)
        )
        return list(await self.session.scalars(statement))

    def add(self, record: Court | PriceRule) -> None:
        self.session.add(record)

    async def delete_price_rule(self, rule: PriceRule) -> None:
        await self.session.delete(rule)
