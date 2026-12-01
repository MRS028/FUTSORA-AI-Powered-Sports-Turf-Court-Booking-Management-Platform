from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.core.schemas import Money, RequestModel
from app.modules.bookings.schemas.booking import VenueDateTime
from app.modules.payments.models import PaymentGateway, PaymentStatus, PaymentType


class OfflineMethod(StrEnum):
    CASH = "cash"
    BKASH = "bkash"
    NAGAD = "nagad"
    CARD = "card"
    BANK = "bank"


class InitializePaymentRequest(RequestModel):
    # no amount here: the server calculates it
    booking_id: int
    payment_type: PaymentType = Field(examples=["advance"])


class OfflinePaymentRequest(RequestModel):
    """Money that staff received directly, not through the gateway."""

    amount: Money
    method: OfflineMethod


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    user_id: int
    amount: Decimal
    currency: str
    method: str | None
    payment_type: PaymentType
    gateway: PaymentGateway
    transaction_id: str
    status: PaymentStatus
    validation_status: str | None
    paid_at: VenueDateTime | None
    created_at: VenueDateTime


class CheckoutResponse(BaseModel):
    payment_id: int
    transaction_id: str
    amount: Decimal
    currency: str
    checkout_url: str


class CallbackResponse(BaseModel):
    payment_id: int
    status: PaymentStatus
