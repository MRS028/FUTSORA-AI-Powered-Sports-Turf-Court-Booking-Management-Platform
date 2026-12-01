from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import ADMIN_ONLY
from app.core.pagination import Page, Pagination
from app.modules.courts.dependencies import CourtServiceDep, PriceRuleServiceDep
from app.modules.courts.models import Court, PriceRule
from app.modules.courts.schemas.court import (
    CourtCreate,
    CourtFilters,
    CourtResponse,
    CourtUpdate,
    PriceRuleCreate,
    PriceRuleResponse,
    PriceRuleUpdate,
)

router = APIRouter(prefix="/courts", tags=["courts"])
price_rule_router = APIRouter(prefix="/price-rules", tags=["courts"], dependencies=ADMIN_ONLY)
admin_router = APIRouter(prefix="/admin/courts", tags=["admin: courts"], dependencies=ADMIN_ONLY)


@router.get("", response_model=Page[CourtResponse])
async def list_courts(
    service: CourtServiceDep, params: Pagination, filters: Annotated[CourtFilters, Query()]
) -> Page[CourtResponse]:
    courts, total = await service.list_courts(params, filters)
    return Page[CourtResponse].create(courts, total, params)


@router.get("/{court_id}", response_model=CourtResponse)
async def get_court(court_id: int, service: CourtServiceDep) -> Court:
    return await service.get_court(court_id, active_only=True)


@router.post(
    "", response_model=CourtResponse, status_code=status.HTTP_201_CREATED, dependencies=ADMIN_ONLY
)
async def create_court(data: CourtCreate, service: CourtServiceDep) -> Court:
    return await service.create_court(data)


@router.patch("/{court_id}", response_model=CourtResponse, dependencies=ADMIN_ONLY)
async def update_court(court_id: int, data: CourtUpdate, service: CourtServiceDep) -> Court:
    return await service.update_court(court_id, data)


@router.delete("/{court_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=ADMIN_ONLY)
async def deactivate_court(court_id: int, service: CourtServiceDep) -> None:
    await service.deactivate_court(court_id)


@router.get("/{court_id}/price-rules", response_model=list[PriceRuleResponse])
async def list_price_rules(court_id: int, service: PriceRuleServiceDep) -> list[PriceRule]:
    # not paginated: a court only has a handful of rules
    return await service.list_rules(court_id)


@router.post(
    "/{court_id}/price-rules",
    response_model=PriceRuleResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=ADMIN_ONLY,
)
async def create_price_rule(
    court_id: int, data: PriceRuleCreate, service: PriceRuleServiceDep
) -> PriceRule:
    return await service.create_rule(court_id, data)


@price_rule_router.patch("/{rule_id}", response_model=PriceRuleResponse)
async def update_price_rule(
    rule_id: int, data: PriceRuleUpdate, service: PriceRuleServiceDep
) -> PriceRule:
    return await service.update_rule(rule_id, data)


@price_rule_router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_price_rule(rule_id: int, service: PriceRuleServiceDep) -> None:
    await service.delete_rule(rule_id)


@admin_router.get("", response_model=Page[CourtResponse])
async def list_all_courts(
    service: CourtServiceDep, params: Pagination, filters: Annotated[CourtFilters, Query()]
) -> Page[CourtResponse]:
    """Includes inactive courts."""
    courts, total = await service.list_courts(params, filters, active_only=False)
    return Page[CourtResponse].create(courts, total, params)
