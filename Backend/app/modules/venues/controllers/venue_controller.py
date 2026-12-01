from fastapi import APIRouter, Query, status

from app.core.dependencies import ADMIN_ONLY
from app.core.pagination import Page, Pagination
from app.modules.venues.dependencies import VenueServiceDep
from app.modules.venues.models import Venue, VenuePolicy
from app.modules.venues.schemas.venue import (
    VenueCreate,
    VenuePolicyRequest,
    VenuePolicyResponse,
    VenueResponse,
    VenueUpdate,
)

router = APIRouter(prefix="/venues", tags=["venues"])
admin_router = APIRouter(prefix="/admin/venues", tags=["admin: venues"], dependencies=ADMIN_ONLY)


@router.get("", response_model=Page[VenueResponse])
async def list_venues(
    service: VenueServiceDep,
    params: Pagination,
    search: str | None = Query(None, max_length=100, description="venue name"),
    area: str | None = Query(None, max_length=100),
) -> Page[VenueResponse]:
    venues, total = await service.list_venues(params, search, area, is_active=True)
    return Page[VenueResponse].create(venues, total, params)


@router.get("/{venue_id}", response_model=VenueResponse)
async def get_venue(venue_id: int, service: VenueServiceDep) -> Venue:
    return await service.get_venue(venue_id, active_only=True)


@router.post(
    "", response_model=VenueResponse, status_code=status.HTTP_201_CREATED, dependencies=ADMIN_ONLY
)
async def create_venue(data: VenueCreate, service: VenueServiceDep) -> Venue:
    return await service.create_venue(data)


@router.patch("/{venue_id}", response_model=VenueResponse, dependencies=ADMIN_ONLY)
async def update_venue(venue_id: int, data: VenueUpdate, service: VenueServiceDep) -> Venue:
    return await service.update_venue(venue_id, data)


@router.delete("/{venue_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=ADMIN_ONLY)
async def deactivate_venue(venue_id: int, service: VenueServiceDep) -> None:
    await service.deactivate_venue(venue_id)


@router.get("/{venue_id}/policy", response_model=VenuePolicyResponse)
async def get_policy(venue_id: int, service: VenueServiceDep) -> VenuePolicy:
    return await service.get_policy(venue_id)


@router.put("/{venue_id}/policy", response_model=VenuePolicyResponse, dependencies=ADMIN_ONLY)
async def set_policy(
    venue_id: int, data: VenuePolicyRequest, service: VenueServiceDep
) -> VenuePolicy:
    return await service.set_policy(venue_id, data)


@admin_router.get("", response_model=Page[VenueResponse])
async def list_all_venues(
    service: VenueServiceDep,
    params: Pagination,
    search: str | None = Query(None, max_length=100),
    area: str | None = Query(None, max_length=100),
    is_active: bool | None = None,
) -> Page[VenueResponse]:
    """Includes inactive venues."""
    venues, total = await service.list_venues(params, search, area, is_active)
    return Page[VenueResponse].create(venues, total, params)
