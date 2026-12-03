from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from app.modules.users.models import UserRole


class UserUpdateRequest(BaseModel):
    """Admin can change only the role and the active flag."""

    model_config = ConfigDict(extra="forbid")

    role: UserRole | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def check_something_to_change(self) -> Self:
        if self.role is None and self.is_active is None:
            raise ValueError("provide role or is_active")
        return self


class CustomerResponse(BaseModel):
    """The little that staff need to know to make a booking."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str


class UserResponse(BaseModel):
    """What the API shows about a user. password_hash is deliberately not here."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str
    role: UserRole
    is_active: bool
    email_verified_at: datetime | None = None
    avatar_url: str | None = None
    created_at: datetime
