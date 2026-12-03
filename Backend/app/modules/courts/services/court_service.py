"""Court rules."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import commit_or_conflict
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.pagination import PageParams
from app.modules.courts.models import Court
from app.modules.courts.repositories.court_repository import CourtRepository
from app.modules.courts.schemas.court import CourtCreate, CourtFilters, CourtUpdate
from app.modules.venues.services.venue_service import VenueService

DUPLICATE_NAME_MESSAGE = "This venue already has a court with that name"


class CourtService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.courts = CourtRepository(session)
        self.venues = VenueService(session)

    async def list_courts(
        self, params: PageParams, filters: CourtFilters, active_only: bool = True
    ) -> tuple[list[Court], int]:
        return await self.courts.list_courts(params.offset, params.size, filters, active_only)

    async def get_court(self, court_id: int, active_only: bool = False) -> Court:
        if active_only:
            court = await self.courts.get_active(court_id)
        else:
            court = await self.courts.get(court_id)
        if court is None:
            raise NotFoundError("Court not found")
        return court

    async def create_court(self, data: CourtCreate) -> Court:
        venue = await self.venues.get_venue(data.venue_id)
        if not venue.is_active:
            raise BusinessRuleError("Cannot add a court to an inactive venue")

        values = data.model_dump()
        values["image_url"] = values["image_url"] or None
        court = Court(**values)
        self.courts.add(court)
        await commit_or_conflict(self.session, DUPLICATE_NAME_MESSAGE)
        await self.session.refresh(court)
        return court

    async def update_court(self, court_id: int, data: CourtUpdate) -> Court:
        court = await self.get_court(court_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            if field == "image_url":
                value = value or None  # an empty text removes the image
            setattr(court, field, value)
        await commit_or_conflict(self.session, DUPLICATE_NAME_MESSAGE)
        await self.session.refresh(court)
        return court

    async def deactivate_court(self, court_id: int) -> None:
        court = await self.get_court(court_id)
        court.is_active = False
        await self.session.commit()
