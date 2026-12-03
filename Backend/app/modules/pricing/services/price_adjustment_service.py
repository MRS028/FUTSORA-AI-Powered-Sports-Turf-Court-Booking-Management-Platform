"""Rules for creating and changing price adjustments."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.pagination import PageParams
from app.modules.courts.services.court_service import CourtService
from app.modules.pricing.models import AdjustmentKind, PriceAdjustment
from app.modules.pricing.repositories.price_adjustment_repository import (
    PriceAdjustmentRepository,
)
from app.modules.pricing.schemas.price_adjustment import AdjustmentCreate, AdjustmentUpdate
from app.modules.venues.services.venue_service import VenueService


class PriceAdjustmentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.adjustments = PriceAdjustmentRepository(session)
        self.venues = VenueService(session)
        self.courts = CourtService(session)

    async def list_adjustments(
        self, params: PageParams, venue_id: int | None = None
    ) -> tuple[list[PriceAdjustment], int]:
        return await self.adjustments.list_adjustments(params.offset, params.size, venue_id)

    async def get_adjustment(self, adjustment_id: int) -> PriceAdjustment:
        adjustment = await self.adjustments.get(adjustment_id)
        if adjustment is None:
            raise NotFoundError("Price adjustment not found")
        return adjustment

    async def create_adjustment(self, data: AdjustmentCreate) -> PriceAdjustment:
        await self.venues.get_venue(data.venue_id)  # 404 if the venue does not exist
        if data.court_id is not None:
            court = await self.courts.get_court(data.court_id)
            if court.venue_id != data.venue_id:
                raise BusinessRuleError("This court does not belong to the venue")

        adjustment = PriceAdjustment(**data.model_dump())
        self.adjustments.add(adjustment)
        await self.session.commit()
        await self.session.refresh(adjustment)
        return adjustment

    async def update_adjustment(
        self, adjustment_id: int, data: AdjustmentUpdate
    ) -> PriceAdjustment:
        adjustment = await self.get_adjustment(adjustment_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(adjustment, field, value)
        if adjustment.valid_to < adjustment.valid_from:
            raise BusinessRuleError("valid_to cannot be before valid_from")
        if adjustment.kind == AdjustmentKind.DISCOUNT and adjustment.percent > 100:
            raise BusinessRuleError("a discount cannot be more than 100 percent")
        await self.session.commit()
        await self.session.refresh(adjustment)
        return adjustment

    async def delete_adjustment(self, adjustment_id: int) -> None:
        adjustment = await self.get_adjustment(adjustment_id)
        await self.adjustments.delete(adjustment)
        await self.session.commit()
