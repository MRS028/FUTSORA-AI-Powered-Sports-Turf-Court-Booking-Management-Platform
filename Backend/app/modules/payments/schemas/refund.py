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


class MyRefundResponse(BaseModel):
    """One refund as its owner sees it, with the booking it belongs to."""

    id: int
    amount: Decimal
    status: RefundStatus
    reason: str
    refund_transaction_id: str
    created_at: VenueDateTime
    updated_at: VenueDateTime
    payment_id: int
    payment_amount: Decimal
    payment_method: str | None
    booking_id: int
    court: str
    venue: str
    start_at: VenueDateTime


class MyRefundSummary(BaseModel):
    refunded: Decimal  # money that is back with the customer
    in_progress: Decimal  # requested or sent to the bank, not confirmed yet
    failed: int  # refunds that did not go through; the venue contacts the customer
