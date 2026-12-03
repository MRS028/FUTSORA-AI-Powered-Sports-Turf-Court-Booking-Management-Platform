"""Arguments of the chat tools. The model writes them, so they are checked like user input."""

from datetime import date, datetime

from pydantic import BaseModel, Field

from app.modules.courts.models import SportType


class FindCourtsArgs(BaseModel):
    sport_type: SportType | None = None


class FreeSlotsArgs(BaseModel):
    court_id: int = Field(ge=1)
    day: date


class PriceQuoteArgs(BaseModel):
    court_id: int = Field(ge=1)
    # venue er local time, jemon 2026-12-04T18:00
    start_at: datetime
    end_at: datetime


class ProposeBookingArgs(PriceQuoteArgs):
    pass


class BookingStatusArgs(BaseModel):
    booking_id: int | None = Field(None, ge=1)


class SearchKnowledgeArgs(BaseModel):
    query: str = Field(min_length=2, max_length=300)


class DailyRevenueArgs(BaseModel):
    day: date | None = None


class RequestLoginArgs(BaseModel):
    pass
