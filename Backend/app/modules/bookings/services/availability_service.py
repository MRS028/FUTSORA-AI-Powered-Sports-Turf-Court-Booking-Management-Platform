"""Which slots of a court are free on a given day."""

from datetime import UTC, date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.bookings.repositories.booking_repository import BookingRepository
from app.modules.bookings.schemas.booking import SlotResponse
from app.modules.bookings.services.pricing_service import PricingService
from app.modules.bookings.services.schedule import day_slots


class AvailabilityService:
    def __init__(self, session: AsyncSession) -> None:
        self.bookings = BookingRepository(session)
        self.pricing = PricingService(session)

    async def day_availability(self, court_id: int, day: date) -> list[SlotResponse]:
        court = await self.pricing.get_bookable_court(court_id)
        venue = court.venue
        slots = day_slots(
            day, venue.open_time, venue.close_time, venue.slot_minutes, get_settings().timezone
        )
        if not slots:
            return []

        # ek query te puro diner booking ani, protita slot er jonno alada query na
        taken = await self.bookings.find_taken(court.id, slots[0][0], slots[-1][1])
        now = datetime.now(UTC)
        adjustments = await self.pricing.adjustments_between(court, slots[0][0], slots[-1][0])

        return [
            SlotResponse(
                start_at=start,
                end_at=end,
                price=self.pricing.price_of_slot(court, start, adjustments),
                is_available=start > now
                and not any(item.start_at < end and item.end_at > start for item in taken),
            )
            for start, end in slots
        ]
