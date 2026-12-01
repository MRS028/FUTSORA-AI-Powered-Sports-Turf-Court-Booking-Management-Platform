"""Dashboard and daily reports. The AI tools and MCP will use this service too."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.config import get_settings
from app.modules.bookings.models import Booking, BookingStatus
from app.modules.courts.models import Court
from app.modules.payments.models import Payment, PaymentStatus, Refund, RefundStatus
from app.modules.reports.repositories.report_repository import (
    MONEY_RECEIVED,
    ReportRepository,
)
from app.modules.reports.schemas.report import (
    AmountByGroup,
    BookingReport,
    CourtSummary,
    CourtUsage,
    DailyReport,
    DayCount,
    Money,
    OccupancyReport,
    Overview,
    PaymentStatistics,
    RecentActivities,
    RecentBooking,
    RecentPayment,
    RevenueCourt,
    RevenueDay,
    RevenueReport,
)
from app.modules.reports.services.periods import (
    day_bounds,
    days_in,
    open_minutes_per_day,
    percentage,
    resolve_range,
)
from app.modules.users.models import User
from app.modules.venues.models import Venue

ZERO = Decimal("0.00")


def money(gross: Decimal, refunds: Decimal) -> Money:
    # + ZERO dile 0 o 0.00 hishebe jay
    return Money(gross=gross + ZERO, refunds=refunds + ZERO, net=gross - refunds + ZERO)


def hours(minutes: int) -> Decimal:
    return (Decimal(minutes) / 60).quantize(Decimal("0.01"))


class ReportService:
    def __init__(self, session: AsyncSession) -> None:
        self.reports = ReportRepository(session)
        self.timezone = get_settings().timezone
        self.timezone_name = get_settings().venue_timezone

    def today(self) -> date:
        return datetime.now(self.timezone).date()

    async def overview(self) -> Overview:
        today = self.today()
        today_start, today_end = day_bounds(today, today, self.timezone)

        bookings = await self.reports.count_by(Booking.status)
        payments = await self.reports.count_by(Payment.status)
        refunds = await self.reports.amounts_by(
            Refund.status, Refund.amount, Refund.status == RefundStatus.REFUNDED
        )
        occupancy = await self.occupancy(today - timedelta(days=29), today)

        return Overview(
            date=today,
            total_venues=await self.reports.count(Venue),
            active_courts=await self.reports.count(Court, Court.is_active),
            total_users=await self.reports.count(User),
            total_bookings=sum(bookings.values()),
            todays_bookings=await self.reports.count(
                Booking,
                Booking.start_at >= today_start,
                Booking.start_at < today_end,
                Booking.status != BookingStatus.CANCELLED,
            ),
            pending_bookings=bookings.get(BookingStatus.PENDING, 0),
            completed_bookings=bookings.get(BookingStatus.COMPLETED, 0),
            cancelled_bookings=bookings.get(BookingStatus.CANCELLED, 0),
            successful_payments=sum(payments.get(status, 0) for status in MONEY_RECEIVED),
            pending_payments=payments.get(PaymentStatus.PENDING, 0),
            failed_payments=payments.get(PaymentStatus.FAILED, 0),
            refunded_count=refunds[0][1] if refunds else 0,
            refunded_amount=(refunds[0][2] if refunds else ZERO) + ZERO,
            todays_revenue=await self._money_between(today, today),
            monthly_revenue=await self._money_between(today.replace(day=1), today),
            utilization_percent_last_30_days=occupancy.utilization_percent,
        )

    async def revenue(self, date_from: date | None, date_to: date | None) -> RevenueReport:
        first, last = resolve_range(date_from, date_to, self.today())
        start, end = day_bounds(first, last, self.timezone)

        received = await self.reports.received_per_day(start, end, self.timezone_name)
        refunded = await self.reports.refunded_per_day(start, end, self.timezone_name)
        # days without any money are shown as zero, so a chart has no gaps
        by_date = [
            RevenueDay(
                date=day,
                **money(received.get(day, ZERO), refunded.get(day, ZERO)).model_dump(),
            )
            for day in days_in(first, last)
        ]

        court_received = await self.reports.received_per_court(start, end)
        court_refunded = await self.reports.refunded_per_court(start, end)
        by_court = [
            RevenueCourt(
                court_id=court.id,
                court_name=court.name,
                venue_name=court.venue_name,
                **money(
                    court_received.get(court.id, ZERO), court_refunded.get(court.id, ZERO)
                ).model_dump(),
            )
            for court in await self.reports.courts_with_venue()
        ]

        return RevenueReport(
            date_from=first,
            date_to=last,
            total=await self._money_between(first, last),
            by_date=by_date,
            by_court=by_court,
        )

    async def bookings(self, date_from: date | None, date_to: date | None) -> BookingReport:
        first, last = resolve_range(date_from, date_to, self.today())
        start, end = day_bounds(first, last, self.timezone)

        by_status = await self.reports.count_by(
            Booking.status, Booking.start_at >= start, Booking.start_at < end
        )
        per_day = await self.reports.bookings_per_day(start, end, self.timezone_name)
        return BookingReport(
            date_from=first,
            date_to=last,
            total=sum(by_status.values()),
            by_status=by_status,
            by_date=[
                DayCount(date=day, bookings=per_day.get(day, 0)) for day in days_in(first, last)
            ],
        )

    async def occupancy(self, date_from: date | None, date_to: date | None) -> OccupancyReport:
        first, last = resolve_range(date_from, date_to, self.today())
        usage = await self.reports.usage_per_court(first, last, self.timezone_name)
        number_of_days = len(days_in(first, last))

        courts = []
        total_booked = total_available = 0
        for court in await self.reports.courts_with_venue():
            bookings, booked = usage.get(court.id, (0, 0))
            available = open_minutes_per_day(court.open_time, court.close_time) * number_of_days
            total_booked += booked
            total_available += available
            courts.append(
                CourtUsage(
                    court_id=court.id,
                    court_name=court.name,
                    venue_name=court.venue_name,
                    sport_type=court.sport_type,
                    bookings=bookings,
                    booked_hours=hours(booked),
                    available_hours=hours(available),
                    utilization_percent=percentage(booked, available),
                )
            )

        return OccupancyReport(
            date_from=first,
            date_to=last,
            utilization_percent=percentage(total_booked, total_available),
            courts=courts,
        )

    async def courts(self, date_from: date | None, date_to: date | None) -> list[CourtSummary]:
        """Usage and net revenue of every active court."""
        occupancy = await self.occupancy(date_from, date_to)
        revenue = await self.revenue(occupancy.date_from, occupancy.date_to)
        net = {court.court_id: court.net for court in revenue.by_court}
        return [
            CourtSummary(**court.model_dump(), net_revenue=net.get(court.court_id, ZERO))
            for court in occupancy.courts
        ]

    async def payment_statistics(
        self, date_from: date | None, date_to: date | None
    ) -> PaymentStatistics:
        first, last = resolve_range(date_from, date_to, self.today())
        start, end = day_bounds(first, last, self.timezone)
        created = (Payment.created_at >= start, Payment.created_at < end)
        refunds = (Refund.created_at >= start, Refund.created_at < end)

        return PaymentStatistics(
            date_from=first,
            date_to=last,
            by_status=await self._grouped(Payment.status, Payment.amount, *created),
            by_gateway=await self._grouped(
                Payment.gateway, Payment.amount, Payment.status.in_(MONEY_RECEIVED), *created
            ),
            refunds_by_status=await self._grouped(Refund.status, Refund.amount, *refunds),
        )

    async def recent_activities(self, limit: int) -> RecentActivities:
        bookings = await self.reports.recent_bookings(limit)
        payments = await self.reports.recent_payments(limit)
        return RecentActivities(
            bookings=[RecentBooking.model_validate(row) for row in bookings],
            payments=[RecentPayment.model_validate(row) for row in payments],
        )

    async def daily_report(self, day: date | None) -> DailyReport:
        day = day or self.today()
        start, end = day_bounds(day, day, self.timezone)
        return DailyReport(
            date=day,
            bookings_by_status=await self.reports.count_by(
                Booking.status, Booking.start_at >= start, Booking.start_at < end
            ),
            revenue=await self._money_between(day, day),
            payments_by_method=await self._grouped(
                Payment.method,
                Payment.amount,
                Payment.status.in_(MONEY_RECEIVED),
                Payment.paid_at >= start,
                Payment.paid_at < end,
            ),
        )

    async def _money_between(self, first: date, last: date) -> Money:
        start, end = day_bounds(first, last, self.timezone)
        return money(
            await self.reports.received(start, end), await self.reports.refunded(start, end)
        )

    async def _grouped(
        self,
        column: InstrumentedAttribute,
        amount: InstrumentedAttribute,
        *conditions: Any,
    ) -> list[AmountByGroup]:
        rows = await self.reports.amounts_by(column, amount, *conditions)
        return [
            AmountByGroup(group=str(group or "unknown"), count=count, amount=total + ZERO)
            for group, count, total in rows
        ]
