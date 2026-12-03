"""All price calculation lives here. Money is always Decimal, never float."""

from collections.abc import Sequence
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from app.modules.courts.models import DayType, PriceRule
from app.modules.pricing.models import PriceAdjustment

CENT = Decimal("0.01")


def round_money(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def percent_of(amount: Decimal, percent: Decimal) -> Decimal:
    return round_money(amount * percent / 100)


def slot_price(
    start_at: datetime,
    base_price: Decimal,
    rules: Sequence[PriceRule],
    weekend_days: Sequence[int],
    timezone: ZoneInfo,
) -> Decimal:
    """Price of the slot that starts at start_at: a matching rule, otherwise the base price."""
    local_start = start_at.astimezone(timezone)
    day_type = DayType.WEEKEND if local_start.weekday() in weekend_days else DayType.WEEKDAY
    clock = local_start.time()

    for rule in rules:
        if rule.day_type != day_type:
            continue
        # end_time 00:00 mane rule ta rat 12ta porjonto
        until_midnight = rule.end_time.hour == 0 and rule.end_time.minute == 0
        if rule.start_time <= clock and (until_midnight or clock < rule.end_time):
            return rule.price
    return base_price


def apply_adjustments(price: Decimal, adjustments: Sequence[PriceAdjustment], day: date) -> Decimal:
    """Raise or lower a slot price with the offers and increases that cover this day."""
    percent = sum(
        (a.signed_percent for a in adjustments if a.valid_from <= day <= a.valid_to), Decimal(0)
    )
    if percent == 0:
        return price
    return max(round_money(price + price * percent / 100), Decimal("0.00"))
