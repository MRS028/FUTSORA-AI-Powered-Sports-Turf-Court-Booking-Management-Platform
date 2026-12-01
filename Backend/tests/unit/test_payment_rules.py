from decimal import Decimal

import pytest

from app.core.exceptions import BusinessRuleError
from app.modules.payments.models import PaymentStatus, PaymentType
from app.modules.payments.services.payment_rules import amount_due, can_change, check_online_amount


@pytest.mark.parametrize(
    "payment_type, already_paid, expected",
    [("advance", "0", "300"), ("full", "0", "1000"), ("balance", "300", "700")],
)
def test_amount_due(payment_type, already_paid, expected):
    amount = amount_due(
        PaymentType(payment_type), Decimal("1000"), Decimal(already_paid), Decimal("300")
    )

    assert amount == Decimal(expected)


@pytest.mark.parametrize(
    "payment_type, already_paid",
    [("advance", "300"), ("full", "300"), ("balance", "0"), ("balance", "1000")],
)
def test_nothing_or_wrong_type_is_rejected(payment_type, already_paid):
    with pytest.raises(BusinessRuleError):
        amount_due(
            PaymentType(payment_type), Decimal("1000"), Decimal(already_paid), Decimal("300")
        )


@pytest.mark.parametrize("amount", ["9.99", "500000.01"])
def test_gateway_amount_limits(amount):
    with pytest.raises(BusinessRuleError):
        check_online_amount(Decimal(amount))


@pytest.mark.parametrize(
    "current, new, allowed",
    [
        ("pending", "paid", True),
        ("failed", "paid", True),
        ("paid", "refunded", True),
        ("paid", "failed", False),
        ("paid", "cancelled", False),
        ("refunded", "paid", False),
    ],
)
def test_payment_status_changes(current, new, allowed):
    assert can_change(current, PaymentStatus(new)) is allowed
