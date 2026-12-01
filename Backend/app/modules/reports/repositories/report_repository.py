"""Aggregate queries. The database does the counting, not Python loops."""

from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Date, Interval, Row, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.modules.bookings.models import Booking, BookingStatus
from app.modules.courts.models import Court
from app.modules.payments.models import Payment, PaymentStatus, Refund, RefundStatus
from app.modules.users.models import User
from app.modules.venues.models import Venue

# payment e taka sotti sotti ashche (pore refund holeo)
MONEY_RECEIVED = (PaymentStatus.PAID, PaymentStatus.PARTIALLY_REFUNDED, PaymentStatus.REFUNDED)
# bookings that really used (or reserved) the court
USED_SLOTS = (BookingStatus.CONFIRMED, BookingStatus.COMPLETED, BookingStatus.NO_SHOW)


def local_day(column: Any, timezone: str) -> Any:
    """The calendar date of a timestamp in the venue's time zone."""
    return cast(func.timezone(timezone, column), Date).label("day")


class ReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ---- counts ----

    async def count(self, model: Any, *conditions: Any) -> int:
        statement = select(func.count()).select_from(model).where(*conditions)
        return await self.session.scalar(statement) or 0

    async def count_by(self, column: InstrumentedAttribute, *conditions: Any) -> dict[str, int]:
        statement = select(column, func.count()).where(*conditions).group_by(column)
        rows = await self.session.execute(statement)
        return {str(key): total for key, total in rows}

    async def amounts_by(
        self, column: InstrumentedAttribute, amount: InstrumentedAttribute, *conditions: Any
    ) -> Sequence[Row]:
        """Rows of (group, count, sum of amount)."""
        statement = (
            select(column, func.count(), func.coalesce(func.sum(amount), 0))
            .where(*conditions)
            .group_by(column)
            .order_by(column)
        )
        return (await self.session.execute(statement)).all()

    # ---- money ----

    async def received(self, start: datetime, end: datetime) -> Decimal:
        statement = select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.status.in_(MONEY_RECEIVED), Payment.paid_at >= start, Payment.paid_at < end
        )
        return Decimal(await self.session.scalar(statement) or 0)

    async def refunded(self, start: datetime, end: datetime) -> Decimal:
        # a refunded row is never changed again, so updated_at is the refund time
        statement = select(func.coalesce(func.sum(Refund.amount), 0)).where(
            Refund.status == RefundStatus.REFUNDED,
            Refund.updated_at >= start,
            Refund.updated_at < end,
        )
        return Decimal(await self.session.scalar(statement) or 0)

    async def received_per_day(
        self, start: datetime, end: datetime, timezone: str
    ) -> dict[date, Decimal]:
        statement = (
            select(local_day(Payment.paid_at, timezone), func.sum(Payment.amount))
            .where(
                Payment.status.in_(MONEY_RECEIVED), Payment.paid_at >= start, Payment.paid_at < end
            )
            .group_by("day")
        )
        return {key: total for key, total in await self.session.execute(statement)}

    async def refunded_per_day(
        self, start: datetime, end: datetime, timezone: str
    ) -> dict[date, Decimal]:
        statement = (
            select(local_day(Refund.updated_at, timezone), func.sum(Refund.amount))
            .where(
                Refund.status == RefundStatus.REFUNDED,
                Refund.updated_at >= start,
                Refund.updated_at < end,
            )
            .group_by("day")
        )
        return {key: total for key, total in await self.session.execute(statement)}

    async def received_per_court(self, start: datetime, end: datetime) -> dict[int, Decimal]:
        statement = (
            select(Booking.court_id, func.sum(Payment.amount))
            .join(Booking, Payment.booking_id == Booking.id)
            .where(
                Payment.status.in_(MONEY_RECEIVED), Payment.paid_at >= start, Payment.paid_at < end
            )
            .group_by(Booking.court_id)
        )
        return {key: total for key, total in await self.session.execute(statement)}

    async def refunded_per_court(self, start: datetime, end: datetime) -> dict[int, Decimal]:
        statement = (
            select(Booking.court_id, func.sum(Refund.amount))
            .select_from(Refund)
            .join(Payment, Refund.payment_id == Payment.id)
            .join(Booking, Payment.booking_id == Booking.id)
            .where(
                Refund.status == RefundStatus.REFUNDED,
                Refund.updated_at >= start,
                Refund.updated_at < end,
            )
            .group_by(Booking.court_id)
        )
        return {key: total for key, total in await self.session.execute(statement)}

    # ---- bookings and courts ----

    async def bookings_per_day(
        self, start: datetime, end: datetime, timezone: str
    ) -> dict[date, int]:
        statement = (
            select(local_day(Booking.start_at, timezone), func.count())
            .where(
                Booking.status != BookingStatus.CANCELLED,
                Booking.start_at >= start,
                Booking.start_at < end,
            )
            .group_by("day")
        )
        return {key: total for key, total in await self.session.execute(statement)}

    async def courts_with_venue(self) -> Sequence[Row]:
        """Active courts of active venues, with the venue fields needed for reports."""
        statement = (
            select(
                Court.id,
                Court.name,
                Court.sport_type,
                Venue.id.label("venue_id"),
                Venue.name.label("venue_name"),
                Venue.open_time,
                Venue.close_time,
            )
            .join(Venue, Court.venue_id == Venue.id)
            .where(Court.is_active, Venue.is_active)
            .order_by(Venue.id, Court.id)
        )
        return (await self.session.execute(statement)).all()

    async def usage_per_court(
        self, first_day: date, last_day: date, timezone: str
    ) -> dict[int, tuple[int, int]]:
        """court id -> (number of bookings, booked minutes) for business days in the range."""
        # open_time biyog korle rat 12tar porer booking ager diner business day te pore
        business_day = cast(
            func.timezone(timezone, Booking.start_at) - cast(Venue.open_time, Interval), Date
        )
        minutes = func.sum(func.extract("epoch", Booking.end_at - Booking.start_at)) / 60
        statement = (
            select(Booking.court_id, func.count(), minutes)
            .join(Court, Booking.court_id == Court.id)
            .join(Venue, Court.venue_id == Venue.id)
            .where(Booking.status.in_(USED_SLOTS), business_day.between(first_day, last_day))
            .group_by(Booking.court_id)
        )
        rows = await self.session.execute(statement)
        return {court_id: (total, int(booked)) for court_id, total, booked in rows}

    # ---- recent activity (joined, so there is no query per row) ----

    async def recent_bookings(self, limit: int) -> Sequence[Row]:
        statement = (
            select(
                Booking.id,
                Booking.status,
                Booking.start_at,
                Booking.total_price,
                Booking.created_at,
                User.name.label("customer_name"),
                Court.name.label("court_name"),
            )
            .join(User, Booking.user_id == User.id)
            .join(Court, Booking.court_id == Court.id)
            .order_by(Booking.created_at.desc(), Booking.id.desc())
            .limit(limit)
        )
        return (await self.session.execute(statement)).all()

    async def recent_payments(self, limit: int) -> Sequence[Row]:
        statement = (
            select(
                Payment.id,
                Payment.booking_id,
                Payment.amount,
                Payment.status,
                Payment.gateway,
                Payment.updated_at,
                User.name.label("customer_name"),
            )
            .join(User, Payment.user_id == User.id)
            .order_by(Payment.updated_at.desc(), Payment.id.desc())
            .limit(limit)
        )
        return (await self.session.execute(statement)).all()
