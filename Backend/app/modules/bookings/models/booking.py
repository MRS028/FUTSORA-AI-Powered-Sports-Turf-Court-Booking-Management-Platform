"""Court bookings."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.model_utils import CreatedAtMixin, check_in

if TYPE_CHECKING:
    from app.modules.courts.models import Court
    from app.modules.payments.models import Payment


class BookingStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class Booking(CreatedAtMixin, Base):
    # Overlap protection is the "bookings_no_overlap" constraint, created in a migration.
    __tablename__ = "bookings"
    __table_args__ = (
        check_in("status", BookingStatus),
        CheckConstraint("end_at > start_at", name="time_order"),
        CheckConstraint("total_price >= 0", name="total_price_not_negative"),
        CheckConstraint("advance_paid BETWEEN 0 AND total_price", name="advance_paid_range"),
        Index("ix_bookings_court_id_start_at", "court_id", "start_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    court_id: Mapped[int] = mapped_column(ForeignKey("courts.id", ondelete="RESTRICT"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(
        String(20), server_default=BookingStatus.PENDING.value, index=True
    )
    total_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    advance_paid: Mapped[Decimal] = mapped_column(Numeric(10, 2), server_default="0")
    # unpaid pending booking ei somoy porjonto slot dhore rakhbe
    hold_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # proof that the customer accepted the venue's terms: when, and a hash of the exact text
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terms_hash: Mapped[str | None] = mapped_column(String(64))
    # customer, staff, or expired (the unpaid hold ran out); empty for old rows
    cancelled_by: Mapped[str | None] = mapped_column(String(20))
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))

    court: Mapped["Court"] = relationship(lazy="raise")
    payments: Mapped[list["Payment"]] = relationship(back_populates="booking", lazy="raise")
