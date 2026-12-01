from typing import Annotated

from fastapi import Depends

from app.core.dependencies import DbSession
from app.modules.venues.services.venue_service import VenueService


def get_venue_service(session: DbSession) -> VenueService:
    return VenueService(session)


VenueServiceDep = Annotated[VenueService, Depends(get_venue_service)]
