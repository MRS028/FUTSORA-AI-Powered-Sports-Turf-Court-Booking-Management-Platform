"""Opening hours and slots. Pure functions, no database."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.core.exceptions import BusinessRuleError

Slot = tuple[datetime, datetime]


def opening_period(day: date, open_time: time, close_time: time, timezone: ZoneInfo) -> Slot:
    """When the venue opens and closes for one business day."""
    opens = datetime.combine(day, open_time, tzinfo=timezone)
    closes = datetime.combine(day, close_time, tzinfo=timezone)
    # close_time open_time er age hole venue porer din bondho hoy
    if close_time <= open_time:
        closes += timedelta(days=1)
    return opens, closes


def day_slots(
    day: date, open_time: time, close_time: time, slot_minutes: int, timezone: ZoneInfo
) -> list[Slot]:
    opens, closes = opening_period(day, open_time, close_time, timezone)
    length = timedelta(minutes=slot_minutes)

    slots = []
    start = opens
    while start + length <= closes:
        slots.append((start, start + length))
        start += length
    return slots


def slots_between(
    start_at: datetime,
    end_at: datetime,
    open_time: time,
    close_time: time,
    slot_minutes: int,
    timezone: ZoneInfo,
) -> list[Slot]:
    """Split a requested booking into slots, or reject it if it does not fit the slot grid."""
    local_day = start_at.astimezone(timezone).date()
    # a time after midnight may belong to the business day that started yesterday
    for day in (local_day, local_day - timedelta(days=1)):
        slots = day_slots(day, open_time, close_time, slot_minutes, timezone)
        selected = [slot for slot in slots if slot[0] >= start_at and slot[1] <= end_at]
        if selected and selected[0][0] == start_at and selected[-1][1] == end_at:
            return selected

    raise BusinessRuleError("The time must match the venue's slots and be within opening hours")
