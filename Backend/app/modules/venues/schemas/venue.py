from datetime import datetime, time

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.schemas import (
    LongText,
    Percent,
    RequestModel,
    ShortText,
    TitleText,
    UpdateModel,
)
from app.integrations.storage.cloudinary import ImageUrl


def check_plain_time(value: time) -> time:
    # opening hours are local venue time, so no seconds and no time zone
    if value.tzinfo or value.second or value.microsecond:
        raise ValueError("use a time like 06:00 or 23:30")
    return value


class VenueCreate(RequestModel):
    name: TitleText
    area: ShortText
    address: LongText
    # default 00:00 - 00:00 = open 24 hours, every day. Give real hours to limit it.
    open_time: time = Field(time(0, 0), examples=["06:00"])
    close_time: time = Field(
        time(0, 0), examples=["23:00"], description="earlier than open_time = next day"
    )
    # every FUTSORA slot is 90 minutes; opening hours must be a whole number of slots
    slot_minutes: int = Field(90, ge=15, le=240, examples=[90])
    image_url: ImageUrl | None = None

    _check_times = field_validator("open_time", "close_time")(check_plain_time)


class VenueUpdate(UpdateModel):
    name: TitleText | None = None
    area: ShortText | None = None
    address: LongText | None = None
    open_time: time | None = None
    close_time: time | None = None
    slot_minutes: int | None = Field(None, ge=15, le=240)
    is_active: bool | None = None
    image_url: ImageUrl | None = None

    _check_times = field_validator("open_time", "close_time")(check_plain_time)


class VenueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    area: str
    address: str
    open_time: time
    close_time: time
    slot_minutes: int
    is_active: bool
    image_url: str | None = None
    open_24_hours: bool = False


class VenuePolicyRequest(RequestModel):
    """The venue owner decides these values; the system has no defaults."""

    advance_percent: Percent
    cancellation_window_hours: int = Field(ge=0, le=720)
    refund_percent: Percent
    hold_minutes: int = Field(gt=0, le=1440, description="how long an unpaid booking is held")


class VenuePolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    venue_id: int
    advance_percent: Percent
    cancellation_window_hours: int
    refund_percent: Percent
    hold_minutes: int
    updated_at: datetime
