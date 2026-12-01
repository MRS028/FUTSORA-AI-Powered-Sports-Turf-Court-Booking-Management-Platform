from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.modules.users.models import UserRole


class UserResponse(BaseModel):
    """What the API shows about a user. password_hash is deliberately not here."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str
    role: UserRole
    is_active: bool
    created_at: datetime
