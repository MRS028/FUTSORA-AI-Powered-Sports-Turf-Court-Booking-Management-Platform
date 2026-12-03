from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    model_validator,
)

from app.core.config import get_settings
from app.core.schemas import RequestModel
from app.modules.bookings.models import BookingStatus


def to_venue_time(value: datetime) -> str:
    # database UTC te ferot dey, user ke venue er local time dekhai
    return value.astimezone(get_settings().timezone).isoformat()


VenueDateTime = Annotated[datetime, PlainSerializer(to_venue_time, return_type=str)]


def check_whole_minute(value: datetime) -> datetime:
    if value.second or value.microsecond:
        raise ValueError("seconds are not allowed")
    return value


# the time zone is required, e.g. 2027-01-05T18:00:00+06:00
SlotTime = Annotated[AwareDatetime, AfterValidator(check_whole_minute)]


class QuoteRequest(RequestModel):
    court_id: int
    start_at: SlotTime = Field(examples=["2027-01-05T18:00:00+06:00"])
    end_at: SlotTime = Field(examples=["2027-01-05T19:00:00+06:00"])

    @model_validator(mode="after")
    def check_order(self) -> Self:
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be after start_at")
        return self


class BookingCreate(QuoteRequest):
    user_id: int | None = Field(None, description="staff and admin only: book for a customer")
    accepted_terms: bool = Field(
        False, description="must be true when the venue has terms and a player books for themselves"
    )


class StatusUpdate(RequestModel):
    # cancelling has its own endpoint
    status: BookingStatus


class SlotResponse(BaseModel):
    start_at: VenueDateTime
    end_at: VenueDateTime
    price: Decimal
    is_available: bool


class SlotPrice(BaseModel):
    start_at: VenueDateTime
    end_at: VenueDateTime
    price: Decimal


class QuoteResponse(BaseModel):
    court_id: int
    currency: str = "BDT"
    slots: list[SlotPrice]
    subtotal: Decimal
    price_notes: list[str] = []  # offers or price increases already inside the slot prices
    discount_percent: Decimal
    discount_amount: Decimal
    total_price: Decimal
    advance_amount: Decimal


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    court_id: int
    user_id: int
    start_at: VenueDateTime
    end_at: VenueDateTime
    status: BookingStatus
    total_price: Decimal
    advance_paid: Decimal
    hold_expires_at: VenueDateTime | None
    cancelled_at: VenueDateTime | None
    cancelled_by: str | None
    terms_accepted_at: VenueDateTime | None
    created_by: int
    created_at: VenueDateTime
