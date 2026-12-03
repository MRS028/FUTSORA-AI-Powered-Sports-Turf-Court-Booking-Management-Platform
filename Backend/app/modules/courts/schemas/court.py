from datetime import time
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.schemas import Money, RequestModel, ShortText, UpdateModel
from app.integrations.storage.cloudinary import ImageUrl
from app.modules.courts.models import DayType, SportType
from app.modules.venues.schemas.venue import check_plain_time


class CourtCreate(RequestModel):
    venue_id: int
    name: ShortText
    sport_type: SportType
    capacity: int = Field(gt=0, le=100)
    base_price: Money = Field(description="price of one slot when no price rule applies")
    image_url: ImageUrl | None = None


class CourtUpdate(UpdateModel):
    name: ShortText | None = None
    sport_type: SportType | None = None
    capacity: int | None = Field(None, gt=0, le=100)
    base_price: Money | None = None
    is_active: bool | None = None
    image_url: ImageUrl | None = None


class CourtResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    venue_id: int
    name: str
    sport_type: SportType
    capacity: int
    base_price: Decimal
    is_active: bool
    image_url: str | None = None


class CourtFilters(BaseModel):
    """Query parameters of the court list."""

    venue_id: int | None = None
    sport_type: SportType | None = None
    min_price: Decimal | None = Field(None, ge=0)
    max_price: Decimal | None = Field(None, ge=0)
    search: str | None = Field(None, max_length=100, description="court name")


class PriceRuleCreate(RequestModel):
    day_type: DayType
    start_time: time = Field(examples=["18:00"])
    end_time: time = Field(examples=["23:00"], description="00:00 means midnight")
    price: Money

    _check_times = field_validator("start_time", "end_time")(check_plain_time)

    @model_validator(mode="after")
    def check_order(self) -> Self:
        if self.end_time != time(0) and self.start_time >= self.end_time:
            raise ValueError(
                "start_time must be before end_time; split a rule that crosses midnight into two"
            )
        return self


class PriceRuleUpdate(UpdateModel):
    day_type: DayType | None = None
    start_time: time | None = None
    end_time: time | None = None
    price: Money | None = None

    _check_times = field_validator("start_time", "end_time")(check_plain_time)


class PriceRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    court_id: int
    day_type: DayType
    start_time: time
    end_time: time
    price: Decimal
