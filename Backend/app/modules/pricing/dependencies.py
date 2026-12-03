from typing import Annotated

from fastapi import Depends

from app.core.dependencies import DbSession
from app.modules.pricing.services.price_adjustment_service import PriceAdjustmentService


def get_adjustment_service(session: DbSession) -> PriceAdjustmentService:
    return PriceAdjustmentService(session)


AdjustmentServiceDep = Annotated[PriceAdjustmentService, Depends(get_adjustment_service)]
