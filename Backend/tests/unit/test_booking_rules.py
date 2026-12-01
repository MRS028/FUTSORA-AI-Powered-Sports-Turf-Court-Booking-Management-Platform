from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from app.core.exceptions import BusinessRuleError, ConflictError
from app.modules.bookings.models import BookingStatus
from app.modules.bookings.services.booking_rules import (
    check_cancellation_allowed,
    check_status_timing,
    check_transition,
)
from app.modules.bookings.services.price_calculator import percent_of, slot_price
from app.modules.bookings.services.schedule import day_slots, slots_between
from app.modules.courts.models import PriceRule

DHAKA = ZoneInfo("Asia/Dhaka")
MONDAY = date(2027, 1, 4)
FRIDAY = date(2027, 1, 8)
WEEKEND = [4, 5]


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=DHAKA)


# ---- slots ----


def test_slots_cover_the_opening_hours():
    slots = day_slots(MONDAY, time(6), time(9), 60, DHAKA)

    assert [start.hour for start, _ in slots] == [6, 7, 8]


def test_overnight_venue_has_slots_after_midnight():
    slots = day_slots(MONDAY, time(22), time(2), 60, DHAKA)

    assert [start.hour for start, _ in slots] == [22, 23, 0, 1]
    assert slots[-1][1] == at(MONDAY + timedelta(days=1), 2)


def test_booking_after_midnight_belongs_to_the_previous_day():
    tuesday = MONDAY + timedelta(days=1)

    slots = slots_between(at(tuesday, 0), at(tuesday, 2), time(22), time(2), 60, DHAKA)

    assert len(slots) == 2


def test_times_in_utc_are_accepted():
    # 12:00 UTC is 18:00 in Dhaka
    start = datetime(2027, 1, 4, 12, tzinfo=UTC)

    assert len(slots_between(start, start + timedelta(hours=2), time(6), time(23), 60, DHAKA)) == 2


@pytest.mark.parametrize(
    "start, end",
    [
        (at(MONDAY, 10, 30), at(MONDAY, 11, 30)),  # not on the slot grid
        (at(MONDAY, 10), at(MONDAY, 10, 45)),  # shorter than a slot
        (at(MONDAY, 5), at(MONDAY, 7)),  # before opening
        (at(MONDAY, 22), at(MONDAY, 23, 59)),  # past closing
        (at(MONDAY, 11), at(MONDAY, 10)),  # backwards
    ],
)
def test_times_outside_the_slot_grid_are_rejected(start, end):
    with pytest.raises(BusinessRuleError):
        slots_between(start, end, time(6), time(23), 60, DHAKA)


# ---- prices ----

RULES = [
    PriceRule(day_type="weekday", start_time=time(18), end_time=time(22), price=Decimal("2000")),
    PriceRule(day_type="weekend", start_time=time(8), end_time=time(0), price=Decimal("2500")),
]


@pytest.mark.parametrize(
    "start, expected",
    [
        (at(MONDAY, 17), "1500"),  # off-peak
        (at(MONDAY, 18), "2000"),  # peak starts
        (at(MONDAY, 22), "1500"),  # end time is not included
        (at(FRIDAY, 7), "1500"),  # weekend, before its rule
        (at(FRIDAY, 23), "2500"),  # weekend rule runs until midnight
    ],
)
def test_slot_price(start, expected):
    price = slot_price(start, Decimal("1500"), RULES, WEEKEND, DHAKA)

    assert price == Decimal(expected)


def test_discount_is_rounded_to_two_decimals():
    assert percent_of(Decimal("333.33"), Decimal("10")) == Decimal("33.33")
    assert percent_of(Decimal("0.05"), Decimal("50")) == Decimal("0.03")


# ---- status changes ----


@pytest.mark.parametrize(
    "current, new",
    [
        ("pending", "confirmed"),
        ("pending", "cancelled"),
        ("confirmed", "completed"),
        ("confirmed", "cancelled"),
        ("confirmed", "no_show"),
    ],
)
def test_allowed_transitions(current, new):
    check_transition(current, BookingStatus(new))


@pytest.mark.parametrize(
    "current, new",
    [
        ("completed", "pending"),
        ("pending", "completed"),
        ("pending", "no_show"),
        ("cancelled", "confirmed"),
        ("no_show", "completed"),
        ("confirmed", "confirmed"),
    ],
)
def test_forbidden_transitions(current, new):
    with pytest.raises(ConflictError):
        check_transition(current, BookingStatus(new))


def test_completion_and_no_show_need_the_time_to_have_passed():
    start, end = at(MONDAY, 10), at(MONDAY, 11)

    check_status_timing(BookingStatus.NO_SHOW, start, end, now=at(MONDAY, 10, 30))
    with pytest.raises(BusinessRuleError):
        check_status_timing(BookingStatus.COMPLETED, start, end, now=at(MONDAY, 10, 30))
    with pytest.raises(BusinessRuleError):
        check_status_timing(BookingStatus.NO_SHOW, start, end, now=at(MONDAY, 9))


@pytest.mark.parametrize(
    "role, status, hours_before, allowed",
    [
        ("player", "confirmed", 25, True),
        ("player", "confirmed", 23, False),  # inside the 24 hour window
        ("staff", "confirmed", 23, False),
        ("admin", "confirmed", 1, True),
        ("player", "pending", 1, True),
        ("player", "pending", -1, False),  # already started
    ],
)
def test_cancellation_window(role, status, hours_before, allowed):
    start = at(MONDAY, 18)
    now = start - timedelta(hours=hours_before)

    if allowed:
        check_cancellation_allowed(role, status, start, 24, now)
    else:
        with pytest.raises(BusinessRuleError):
            check_cancellation_allowed(role, status, start, 24, now)
