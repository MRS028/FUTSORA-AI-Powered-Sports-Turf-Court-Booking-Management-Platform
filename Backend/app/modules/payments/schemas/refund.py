from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.schemas import LongText, Money, RequestModel
from app.modules.bookings.schemas.booking import VenueDateTime
from app.modules.payments.models import RefundStatus


class RefundRequest(RequestModel):
    # leave amount out to use the venue's refund policy
    amount: Money | None = None
    reason: LongText = Field(examples=["Customer cancelled the booking"])


class RefundUpdate(RequestModel):
    """For a refund whose result is unknown, after checking the merchant panel."""

    gateway_reference: str | None = Field(None, min_length=3, max_length=100)
    mark_failed: bool = False

    @model_validator(mode="after")
    def check_one_action(self) -> Self:
        if bool(self.gateway_reference) == self.mark_failed:
            raise ValueError("send either gateway_reference or mark_failed=true")
        return self


class ReviewRequest(RequestModel):
    accept: bool


class RefundQuote(BaseModel):
    payment_id: int
    policy_amount: Decimal  # what the venue rules give
    refundable_amount: Decimal  # the most an admin can still refund


class RefundResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    payment_id: int
    amount: Decimal
    refund_transaction_id: str
    gateway_reference: str | None
    status: RefundStatus
    reason: str
    requested_by: int
    created_at: VenueDateTime
    updated_at: VenueDateTime
