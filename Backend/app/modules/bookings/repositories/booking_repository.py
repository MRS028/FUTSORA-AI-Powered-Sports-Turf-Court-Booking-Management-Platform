"""Database queries for bookings."""

from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import ColumnElement, and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import paginate
from app.modules.bookings.models import Booking, BookingStatus
from app.modules.courts.models import Court
from app.modules.notifications.services import events


class BookingFilters(BaseModel):
    """Query parameters of the booking list."""

    status: BookingStatus | None = None
    court_id: int | None = None
    venue_id: int | None = None
    user_id: int | None = None
    starts_from: datetime | None = None
    starts_before: datetime | None = None


# a pending booking whose hold time is over does not block the slot any more
def hold_is_over() -> ColumnElement[bool]:
    return and_(
        Booking.status == BookingStatus.PENDING,
        Booking.advance_paid == 0,
        Booking.hold_expires_at < func.now(),
    )


class BookingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, booking_id: int) -> Booking | None:
        return await self.session.get(Booking, booking_id)

    async def get_for_update(self, booking_id: int) -> Booking | None:
        # row lock: ek booking eksathe duijon cancel/confirm korte parbe na
        return await self.session.get(
            Booking, booking_id, with_for_update=True, populate_existing=True
        )

    async def find_taken(
        self, court_id: int, start_at: datetime, end_at: datetime
    ) -> list[Booking]:
        """Bookings that occupy the court somewhere inside the given period."""
        statement = select(Booking).where(
            Booking.court_id == court_id,
            Booking.status != BookingStatus.CANCELLED,
            Booking.start_at < end_at,
            Booking.end_at > start_at,
            # NULL hold_expires_at means the booking never expires
            or_(~hold_is_over(), Booking.hold_expires_at.is_(None)),
        )
        return list(await self.session.scalars(statement))

    async def count_active_holds(self, user_id: int) -> int:
        """Unpaid bookings of a player that still hold a slot."""
        statement = (
            select(func.count())
            .select_from(Booking)
            .where(
                Booking.user_id == user_id,
                Booking.status == BookingStatus.PENDING,
                Booking.hold_expires_at.is_not(None),
            )
        )
        return await self.session.scalar(statement) or 0

    async def cancel_expired_holds(self) -> None:
        statement = (
            update(Booking)
            .where(hold_is_over())
            .values(status=BookingStatus.CANCELLED, cancelled_at=func.now(), cancelled_by="expired")
            .returning(Booking.id, Booking.user_id)
        )
        # tell each customer once; the rows are changed in this same transaction
        for booking_id, user_id in (await self.session.execute(statement)).all():
            events.hold_expired(self.session, booking_id, user_id)

    async def list_bookings(
        self, offset: int, limit: int, filters: BookingFilters
    ) -> tuple[list[Booking], int]:
        statement = select(Booking).order_by(Booking.start_at.desc(), Booking.id.desc())
        if filters.status is not None:
            statement = statement.where(Booking.status == filters.status)
        if filters.court_id is not None:
            statement = statement.where(Booking.court_id == filters.court_id)
        if filters.venue_id is not None:
            statement = statement.join(Court).where(Court.venue_id == filters.venue_id)
        if filters.user_id is not None:
            statement = statement.where(Booking.user_id == filters.user_id)
        if filters.starts_from is not None:
            statement = statement.where(Booking.start_at >= filters.starts_from)
        if filters.starts_before is not None:
            statement = statement.where(Booking.start_at < filters.starts_before)
        return await paginate(self.session, statement, offset, limit)

    def add(self, booking: Booking) -> None:
        self.session.add(booking)
