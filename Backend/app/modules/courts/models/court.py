"""Courts and their peak / off-peak price rules."""

from datetime import time
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.model_utils import check_in

if TYPE_CHECKING:
    from app.modules.venues.models import Venue


class SportType(StrEnum):
    FOOTBALL = "football"
    FUTSAL = "futsal"
    CRICKET = "cricket"
    BADMINTON = "badminton"


class DayType(StrEnum):
    WEEKDAY = "weekday"
    WEEKEND = "weekend"


class Court(Base):
    __tablename__ = "courts"
    __table_args__ = (
        UniqueConstraint("venue_id", "name"),
        check_in("sport_type", SportType),
        CheckConstraint("capacity > 0", name="capacity_positive"),
        CheckConstraint("base_price >= 0", name="base_price_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(100))
    sport_type: Mapped[str] = mapped_column(String(20))
    capacity: Mapped[int]
    base_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    is_active: Mapped[bool] = mapped_column(server_default=true())
    image_url: Mapped[str | None] = mapped_column(String(500))

    venue: Mapped["Venue"] = relationship(back_populates="courts", lazy="raise")
    price_rules: Mapped[list["PriceRule"]] = relationship(lazy="raise", passive_deletes=True)


class PriceRule(Base):
    __tablename__ = "price_rules"
    __table_args__ = (
        UniqueConstraint("court_id", "day_type", "start_time"),
        check_in("day_type", DayType),
        # end_time 00:00 means the rule runs until midnight
        CheckConstraint("start_time < end_time OR end_time = '00:00'", name="time_order"),
        CheckConstraint("price >= 0", name="price_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    court_id: Mapped[int] = mapped_column(ForeignKey("courts.id", ondelete="CASCADE"))
    day_type: Mapped[str] = mapped_column(String(10))
    start_time: Mapped[time]
    end_time: Mapped[time]
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
