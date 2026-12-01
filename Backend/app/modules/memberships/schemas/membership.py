from datetime import date
from decimal import Decimal
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.schemas import RequestModel, UpdateModel

Discount = Annotated[Decimal, Field(gt=0, le=100, max_digits=5, decimal_places=2)]


class MembershipCreate(RequestModel):
    user_id: int
    venue_id: int
    discount_percent: Discount
    valid_from: date
    valid_to: date = Field(description="last day the discount applies (included)")

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.valid_to < self.valid_from:
            raise ValueError("valid_to cannot be before valid_from")
        return self


class MembershipUpdate(UpdateModel):
    discount_percent: Discount | None = None
    valid_from: date | None = None
    valid_to: date | None = None


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    venue_id: int
    discount_percent: Decimal
    valid_from: date
    valid_to: date
