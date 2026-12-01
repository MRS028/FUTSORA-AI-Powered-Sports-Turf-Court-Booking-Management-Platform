"""Database queries for venues and their policies."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import paginate
from app.modules.venues.models import Venue, VenuePolicy


class VenueRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, venue_id: int) -> Venue | None:
        return await self.session.get(Venue, venue_id)

    async def get_policy(self, venue_id: int) -> VenuePolicy | None:
        return await self.session.get(VenuePolicy, venue_id)

    async def list_venues(
        self,
        offset: int,
        limit: int,
        search: str | None = None,
        area: str | None = None,
        is_active: bool | None = None,
    ) -> tuple[list[Venue], int]:
        statement = select(Venue).order_by(Venue.id)
        if search:
            statement = statement.where(Venue.name.icontains(search, autoescape=True))
        if area:
            statement = statement.where(Venue.area.icontains(area, autoescape=True))
        if is_active is not None:
            statement = statement.where(Venue.is_active == is_active)
        return await paginate(self.session, statement, offset, limit)

    def add(self, record: Venue | VenuePolicy) -> None:
        self.session.add(record)
