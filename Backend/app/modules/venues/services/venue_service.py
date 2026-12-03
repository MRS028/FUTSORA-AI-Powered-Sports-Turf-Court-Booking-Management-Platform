"""Venue and venue policy rules."""

from datetime import time

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.pagination import PageParams
from app.modules.venues.models import Venue, VenuePolicy
from app.modules.venues.repositories.venue_repository import VenueRepository
from app.modules.venues.schemas.venue import VenueCreate, VenuePolicyRequest, VenueUpdate


def to_minutes(value: time) -> int:
    return value.hour * 60 + value.minute


def check_opening_hours(open_time: time, close_time: time, slot_minutes: int) -> None:
    if open_time == close_time and open_time != time(0, 0):
        # the same time twice is only allowed as 00:00 - 00:00, which means open 24 hours
        raise BusinessRuleError("For a venue open 24 hours use 00:00 for both times")

    # modulo 1440 dile rat 12 tar porer closing time o thik moto hisab hoy
    open_duration = (to_minutes(close_time) - to_minutes(open_time)) % (24 * 60) or 24 * 60
    if open_duration % slot_minutes != 0:
        raise BusinessRuleError("Opening hours must divide evenly into slots of slot_minutes")


class VenueService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.venues = VenueRepository(session)

    async def list_venues(
        self,
        params: PageParams,
        search: str | None,
        area: str | None,
        is_active: bool | None,
    ) -> tuple[list[Venue], int]:
        return await self.venues.list_venues(params.offset, params.size, search, area, is_active)

    async def get_venue(self, venue_id: int, active_only: bool = False) -> Venue:
        venue = await self.venues.get(venue_id)
        if venue is None or (active_only and not venue.is_active):
            raise NotFoundError("Venue not found")
        return venue

    async def create_venue(self, data: VenueCreate) -> Venue:
        check_opening_hours(data.open_time, data.close_time, data.slot_minutes)
        values = data.model_dump()
        values["image_url"] = values["image_url"] or None
        for field in ("description", "phone", "terms"):
            values[field] = values[field] or None
        venue = Venue(**values)
        self.venues.add(venue)
        await self.session.commit()
        await self.session.refresh(venue)
        return venue

    async def update_venue(self, venue_id: int, data: VenueUpdate) -> Venue:
        venue = await self.get_venue(venue_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            if field in ("image_url", "description", "phone", "terms"):
                value = value or None  # an empty text removes it
            if field == "facilities" and value is None:
                continue
            setattr(venue, field, value)
        # checked after applying the changes, so a partial update cannot break the hours
        check_opening_hours(venue.open_time, venue.close_time, venue.slot_minutes)
        await self.session.commit()
        await self.session.refresh(venue)
        return venue

    async def deactivate_venue(self, venue_id: int) -> None:
        # booking history er jonno delete na kore inactive kori
        venue = await self.get_venue(venue_id)
        venue.is_active = False
        await self.session.commit()

    async def get_policy(self, venue_id: int) -> VenuePolicy:
        await self.get_venue(venue_id, active_only=True)
        policy = await self.venues.get_policy(venue_id)
        if policy is None:
            raise NotFoundError("This venue has not set a policy yet")
        return policy

    async def set_policy(self, venue_id: int, data: VenuePolicyRequest) -> VenuePolicy:
        await self.get_venue(venue_id)
        policy = await self.venues.get_policy(venue_id)
        if policy is None:
            policy = VenuePolicy(venue_id=venue_id)
            self.venues.add(policy)
        for field, value in data.model_dump().items():
            setattr(policy, field, value)
        await self.session.commit()
        await self.session.refresh(policy)
        return policy
