"""Date ranges in venue local time. Pure functions."""

from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from app.core.exceptions import BusinessRuleError

MAX_DAYS = 366


def resolve_range(date_from: date | None, date_to: date | None, today: date) -> tuple[date, date]:
    """Default is the last 30 days ending today."""
    end = date_to or today
    start = date_from or end - timedelta(days=29)
    if start > end:
        raise BusinessRuleError("date_from cannot be after date_to")
    if (end - start).days >= MAX_DAYS:
        raise BusinessRuleError(f"A report can cover at most {MAX_DAYS} days")
    return start, end


def day_bounds(first_day: date, last_day: date, timezone: ZoneInfo) -> tuple[datetime, datetime]:
    """From midnight of first_day up to (not including) midnight after last_day."""
    start = datetime.combine(first_day, time(0), tzinfo=timezone)
    end = datetime.combine(last_day + timedelta(days=1), time(0), tzinfo=timezone)
    return start, end


def days_in(first_day: date, last_day: date) -> list[date]:
    return [first_day + timedelta(days=index) for index in range((last_day - first_day).days + 1)]


def open_minutes_per_day(open_time: time, close_time: time) -> int:
    opens = open_time.hour * 60 + open_time.minute
    closes = close_time.hour * 60 + close_time.minute
    return (closes - opens) % (24 * 60) or 24 * 60  # the same time twice = open 24 hours


def percentage(part: Decimal | int, whole: Decimal | int) -> Decimal:
    if not whole:
        return Decimal("0.00")
    value = Decimal(part) * 100 / Decimal(whole)
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
