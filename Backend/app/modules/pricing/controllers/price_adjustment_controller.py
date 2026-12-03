from fastapi import APIRouter, status

from app.core.dependencies import ADMIN_ONLY
from app.core.pagination import Page, Pagination
from app.modules.pricing.dependencies import AdjustmentServiceDep
from app.modules.pricing.models import PriceAdjustment
from app.modules.pricing.schemas.price_adjustment import (
    AdjustmentCreate,
    AdjustmentResponse,
    AdjustmentUpdate,
)

# the venue owner raises or lowers prices for some dates (Eid, offers, tournaments)
router = APIRouter(prefix="/price-adjustments", tags=["price-adjustments"], dependencies=ADMIN_ONLY)


@router.get("", response_model=Page[AdjustmentResponse])
async def list_adjustments(
    service: AdjustmentServiceDep, params: Pagination, venue_id: int | None = None
) -> Page[AdjustmentResponse]:
    items, total = await service.list_adjustments(params, venue_id)
    return Page[AdjustmentResponse].create(items, total, params)


@router.post("", response_model=AdjustmentResponse, status_code=status.HTTP_201_CREATED)
async def create_adjustment(
    data: AdjustmentCreate, service: AdjustmentServiceDep
) -> PriceAdjustment:
    return await service.create_adjustment(data)


@router.patch("/{adjustment_id}", response_model=AdjustmentResponse)
async def update_adjustment(
    adjustment_id: int, data: AdjustmentUpdate, service: AdjustmentServiceDep
) -> PriceAdjustment:
    return await service.update_adjustment(adjustment_id, data)


@router.delete("/{adjustment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_adjustment(adjustment_id: int, service: AdjustmentServiceDep) -> None:
    await service.delete_adjustment(adjustment_id)
