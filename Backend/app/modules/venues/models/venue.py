"""Venues and their booking policies."""

from datetime import datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.courts.models import Court


class Venue(Base):
    __tablename__ = "venues"
    __table_args__ = (
        CheckConstraint("slot_minutes BETWEEN 15 AND 240", name="slot_minutes_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    area: Mapped[str] = mapped_column(String(100))
    address: Mapped[str] = mapped_column(String(255))
    # close_time may be earlier than open_time when a venue stays open past midnight
    open_time: Mapped[time]
    close_time: Mapped[time]
    slot_minutes: Mapped[int]
    is_active: Mapped[bool] = mapped_column(server_default=true())
    image_url: Mapped[str | None] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(String(20))
    # short list like ["Parking", "Floodlights", "Changing room"]
    facilities: Mapped[list[str]] = mapped_column(ARRAY(String(50)), server_default="{}")
    # the venue's own terms and conditions, shown to the customer before booking
    terms: Mapped[str | None] = mapped_column(Text)

    @property
    def open_24_hours(self) -> bool:
        # 00:00 - 00:00 is how "open all day, every day" is stored
        return self.open_time == self.close_time == time(0, 0)

    # lazy="raise" forces us to load relations on purpose and avoids N+1 queries
    courts: Mapped[list["Court"]] = relationship(back_populates="venue", lazy="raise")
    policy: Mapped["VenuePolicy | None"] = relationship(lazy="raise")


class VenuePolicy(Base):
    """Rules set by the venue owner. There are no defaults for money related values."""

    __tablename__ = "venue_policies"
    __table_args__ = (
        CheckConstraint("advance_percent BETWEEN 0 AND 100", name="advance_percent_range"),
        CheckConstraint("refund_percent BETWEEN 0 AND 100", name="refund_percent_range"),
        CheckConstraint("cancellation_window_hours >= 0", name="cancellation_window_positive"),
        CheckConstraint("hold_minutes > 0", name="hold_minutes_positive"),
    )

    venue_id: Mapped[int] = mapped_column(
        ForeignKey("venues.id", ondelete="CASCADE"), primary_key=True
    )
    advance_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    cancellation_window_hours: Mapped[int]
    refund_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    hold_minutes: Mapped[int]
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
