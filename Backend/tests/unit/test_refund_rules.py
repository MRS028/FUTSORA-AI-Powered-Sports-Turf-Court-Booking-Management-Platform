from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.modules.payments.services.refund_rules import excess_payment, policy_refund

START = datetime(2027, 1, 10, 18, tzinfo=UTC)


@pytest.mark.parametrize(
    "hours_before, expected",
    [(48, "240.00"), (24, "240.00"), (23, "0.00")],
)
def test_refund_depends_on_the_cancellation_window(hours_before, expected):
    cancelled_at = START - timedelta(hours=hours_before)

    amount = policy_refund(Decimal("300"), Decimal("80"), 24, START, cancelled_at)

    assert amount == Decimal(expected)


@pytest.mark.parametrize(
    "paid_total, payment, expected",
    [("1000", "700", "0"), ("1300", "1000", "300"), ("2000", "1000", "1000")],
)
def test_excess_of_an_overpaid_booking(paid_total, payment, expected):
    excess = excess_payment(Decimal(paid_total), Decimal("1000"), Decimal(payment))

    assert excess == Decimal(expected)
