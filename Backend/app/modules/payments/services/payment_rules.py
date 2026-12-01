"""Pure payment rules: amounts and allowed status changes."""

from decimal import Decimal

from app.core.exceptions import BusinessRuleError
from app.modules.payments.models import PaymentStatus, PaymentType

# limits written in the SSLCommerz documentation
MIN_ONLINE_AMOUNT = Decimal("10.00")
MAX_ONLINE_AMOUNT = Decimal("500000.00")

# "failed" or "cancelled" can still become "paid": if the gateway confirms the money,
# the customer really paid, whatever an earlier callback said.
ALLOWED_TRANSITIONS: dict[PaymentStatus, set[PaymentStatus]] = {
    PaymentStatus.PENDING: {
        PaymentStatus.PROCESSING,
        PaymentStatus.PAID,
        PaymentStatus.FAILED,
        PaymentStatus.CANCELLED,
    },
    PaymentStatus.PROCESSING: {PaymentStatus.PAID, PaymentStatus.FAILED},
    PaymentStatus.FAILED: {PaymentStatus.PAID, PaymentStatus.PROCESSING},
    PaymentStatus.CANCELLED: {PaymentStatus.PAID, PaymentStatus.PROCESSING},
    PaymentStatus.PAID: {PaymentStatus.REFUNDED, PaymentStatus.PARTIALLY_REFUNDED},
    PaymentStatus.PARTIALLY_REFUNDED: {
        PaymentStatus.REFUNDED,
        PaymentStatus.PARTIALLY_REFUNDED,
    },
}

# money already received: callbacks must not change these any more
SETTLED_STATUSES = {
    PaymentStatus.PAID,
    PaymentStatus.REFUNDED,
    PaymentStatus.PARTIALLY_REFUNDED,
}


def can_change(current: str, new: PaymentStatus) -> bool:
    return new in ALLOWED_TRANSITIONS.get(PaymentStatus(current), set())


def amount_due(
    payment_type: PaymentType, total: Decimal, already_paid: Decimal, advance: Decimal
) -> Decimal:
    """How much the customer has to pay now. The client never chooses this."""
    remaining = total - already_paid
    if remaining <= 0:
        raise BusinessRuleError("This booking is already fully paid")

    if payment_type == PaymentType.ADVANCE:
        due = advance - already_paid
        if due <= 0:
            raise BusinessRuleError("No advance is due for this booking")
        return due
    if payment_type == PaymentType.FULL and already_paid > 0:
        raise BusinessRuleError("Part of this booking is paid already; use 'balance'")
    if payment_type == PaymentType.BALANCE and already_paid == 0:
        raise BusinessRuleError("Nothing is paid yet; use 'advance' or 'full'")
    return remaining


def check_online_amount(amount: Decimal) -> None:
    if not MIN_ONLINE_AMOUNT <= amount <= MAX_ONLINE_AMOUNT:
        raise BusinessRuleError(
            f"Online payment must be between {MIN_ONLINE_AMOUNT} and {MAX_ONLINE_AMOUNT} BDT"
        )
