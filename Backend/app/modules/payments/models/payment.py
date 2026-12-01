"""Payments and refunds."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.model_utils import TimestampMixin, check_in

if TYPE_CHECKING:
    from app.modules.bookings.models import Booking


class PaymentStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    PAID = "paid"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


class PaymentType(StrEnum):
    ADVANCE = "advance"
    FULL = "full"
    BALANCE = "balance"


class PaymentGateway(StrEnum):
    SSLCOMMERZ = "sslcommerz"
    OFFLINE = "offline"


class RefundStatus(StrEnum):
    REQUESTED = "requested"
    PROCESSING = "processing"
    REFUNDED = "refunded"
    FAILED = "failed"


class Payment(TimestampMixin, Base):
    """One money transaction. Card numbers and CVV are never stored."""

    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("gateway", "gateway_transaction_id"),
        check_in("status", PaymentStatus),
        check_in("payment_type", PaymentType),
        check_in("gateway", PaymentGateway),
        CheckConstraint("amount > 0", name="amount_positive"),
        Index("ix_payments_status_paid_at", "status", "paid_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="RESTRICT"), index=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    currency: Mapped[str] = mapped_column(String(3), server_default="BDT")
    # cash, bkash, card type etc. Unknown until the customer actually pays.
    method: Mapped[str | None] = mapped_column(String(50))
    payment_type: Mapped[str] = mapped_column(String(20))
    gateway: Mapped[str] = mapped_column(String(20))
    # our own id; SSLCommerz allows at most 30 characters for tran_id
    transaction_id: Mapped[str] = mapped_column(String(30), unique=True)
    gateway_transaction_id: Mapped[str | None] = mapped_column(String(100))
    # SSLCommerz sessionkey (to query later) and val_id (the validation reference)
    session_key: Mapped[str | None] = mapped_column(String(100))
    validation_id: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), server_default=PaymentStatus.PENDING.value)
    validation_status: Mapped[str | None] = mapped_column(String(30))
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    booking: Mapped["Booking"] = relationship(back_populates="payments", lazy="raise")
    refunds: Mapped[list["Refund"]] = relationship(lazy="raise")


class Refund(TimestampMixin, Base):
    __tablename__ = "refunds"
    __table_args__ = (
        check_in("status", RefundStatus),
        CheckConstraint("amount > 0", name="amount_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    payment_id: Mapped[int] = mapped_column(
        ForeignKey("payments.id", ondelete="RESTRICT"), index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    refund_transaction_id: Mapped[str] = mapped_column(String(30), unique=True)
    gateway_reference: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), server_default=RefundStatus.REQUESTED.value)
    reason: Mapped[str] = mapped_column(String(255))
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
