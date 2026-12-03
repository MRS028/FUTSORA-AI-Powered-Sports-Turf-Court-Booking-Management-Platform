"""Offers (discount) and surcharges (price increase) set by the venue owner for some dates."""

from datetime import date
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Numeric, String, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AdjustmentKind(StrEnum):
    DISCOUNT = "discount"  # price goes down
    INCREASE = "increase"  # price goes up (Eid, holidays, tournaments)


class PriceAdjustment(Base):
    __tablename__ = "price_adjustments"
    __table_args__ = (
        CheckConstraint("percent > 0 AND percent <= 300", name="percent_range"),
        CheckConstraint("valid_to >= valid_from", name="date_order"),
        Index("ix_price_adjustments_venue_id_dates", "venue_id", "valid_from", "valid_to"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id", ondelete="CASCADE"))
    # empty = every court of the venue
    court_id: Mapped[int | None] = mapped_column(ForeignKey("courts.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    kind: Mapped[AdjustmentKind] = mapped_column(String(20))
    percent: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    valid_from: Mapped[date]
    valid_to: Mapped[date]
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())

    @property
    def signed_percent(self) -> Decimal:
        return -self.percent if self.kind == AdjustmentKind.DISCOUNT else self.percent
