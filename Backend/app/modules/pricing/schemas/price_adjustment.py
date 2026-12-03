from datetime import date
from decimal import Decimal
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.schemas import RequestModel, ShortText, UpdateModel
from app.modules.pricing.models import AdjustmentKind

Percent = Annotated[Decimal, Field(gt=0, le=300, max_digits=5, decimal_places=2)]


class AdjustmentCreate(RequestModel):
    venue_id: int
    court_id: int | None = Field(None, description="empty = every court of the venue")
    name: ShortText
    kind: AdjustmentKind
    percent: Percent
    valid_from: date
    valid_to: date = Field(description="last day it applies (included)")

    @model_validator(mode="after")
    def check_rules(self) -> Self:
        if self.valid_to < self.valid_from:
            raise ValueError("valid_to cannot be before valid_from")
        if self.kind == AdjustmentKind.DISCOUNT and self.percent > 100:
            raise ValueError("a discount cannot be more than 100 percent")
        return self


class AdjustmentUpdate(UpdateModel):
    name: ShortText | None = None
    percent: Percent | None = None
    valid_from: date | None = None
    valid_to: date | None = None
    is_active: bool | None = None


class AdjustmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    venue_id: int
    court_id: int | None
    name: str
    kind: AdjustmentKind
    percent: Decimal
    valid_from: date
    valid_to: date
    is_active: bool
