"""Price quotes. The API, booking creation and (later) the AI tools all use this."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.modules.bookings.schemas.booking import QuoteResponse, SlotPrice
from app.modules.bookings.services.price_calculator import percent_of, slot_price
from app.modules.bookings.services.schedule import slots_between
from app.modules.courts.models import Court
from app.modules.courts.repositories.court_repository import CourtRepository
from app.modules.memberships.repositories.membership_repository import MembershipRepository


class PricingService:
    def __init__(self, session: AsyncSession) -> None:
        self.courts = CourtRepository(session)
        self.memberships = MembershipRepository(session)

    async def get_bookable_court(self, court_id: int) -> Court:
        """An active court with its venue, policy and price rules loaded."""
        court = await self.courts.get_with_pricing(court_id)
        if court is None:
            raise NotFoundError("Court not found")
        return court

    def price_of_slot(self, court: Court, start_at: datetime) -> Decimal:
        settings = get_settings()
        return slot_price(
            start_at, court.base_price, court.price_rules, settings.weekend_days, settings.timezone
        )

    async def quote(
        self, court_id: int, start_at: datetime, end_at: datetime, user_id: int
    ) -> QuoteResponse:
        court = await self.get_bookable_court(court_id)
        return await self.quote_for_court(court, start_at, end_at, user_id)

    async def quote_for_court(
        self, court: Court, start_at: datetime, end_at: datetime, user_id: int
    ) -> QuoteResponse:
        policy = court.venue.policy
        if policy is None:
            raise BusinessRuleError("This venue has not set its booking policy yet")

        venue = court.venue
        timezone = get_settings().timezone
        periods = slots_between(
            start_at, end_at, venue.open_time, venue.close_time, venue.slot_minutes, timezone
        )
        slots = [
            SlotPrice(start_at=start, end_at=end, price=self.price_of_slot(court, start))
            for start, end in periods
        ]
        subtotal = sum((slot.price for slot in slots), Decimal("0.00"))

        discount_percent = await self._discount_percent(
            user_id, venue.id, start_at.astimezone(timezone).date()
        )
        discount_amount = percent_of(subtotal, discount_percent)
        total = subtotal - discount_amount

        return QuoteResponse(
            court_id=court.id,
            slots=slots,
            subtotal=subtotal,
            discount_percent=discount_percent,
            discount_amount=discount_amount,
            total_price=total,
            advance_amount=percent_of(total, policy.advance_percent),
        )

    async def _discount_percent(self, user_id: int, venue_id: int, day: date) -> Decimal:
        membership = await self.memberships.get_valid(user_id, venue_id, day)
        return membership.discount_percent if membership else Decimal("0")
