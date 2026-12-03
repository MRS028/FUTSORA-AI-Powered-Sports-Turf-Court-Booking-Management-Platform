"""User accounts and their roles."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, String, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.model_utils import TimestampMixin, check_in


class UserRole(StrEnum):
    ADMIN = "admin"
    STAFF = "staff"
    PLAYER = "player"


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        check_in("role", UserRole),
        # same email boro hater/choto hater diye duibar register kora jabe na
        CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    phone: Mapped[str] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), server_default=UserRole.PLAYER.value)
    is_active: Mapped[bool] = mapped_column(server_default=true())
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    # empty until the user clicks the link in the verification email
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
