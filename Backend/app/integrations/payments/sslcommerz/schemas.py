"""The parts of SSLCommerz responses that we use. Other fields are ignored."""

from decimal import Decimal

from pydantic import BaseModel


class CheckoutRequest(BaseModel):
    transaction_id: str
    amount: Decimal
    currency: str
    product_name: str
    customer_name: str
    customer_email: str
    customer_phone: str
    address: str
    city: str


class CheckoutSession(BaseModel):
    checkout_url: str
    session_key: str


class ValidationResult(BaseModel):
    """Answer of the order validation API."""

    status: str  # VALID, VALIDATED or INVALID_TRANSACTION
    tran_id: str | None = None
    val_id: str | None = None
    amount: Decimal | None = None
    currency_type: str | None = None  # currency the customer was asked to pay
    currency_amount: Decimal | None = None
    bank_tran_id: str | None = None
    card_type: str | None = None
    risk_level: str | None = None  # "1" means high risk

    @property
    def is_successful(self) -> bool:
        return self.status in ("VALID", "VALIDATED")


class RefundResult(BaseModel):
    """Answer of the refund request or the refund status query."""

    status: str  # request: success, processing, failed. query: refunded, processing, cancelled
    reference: str | None = None  # refund_ref_id
    error: str | None = None
