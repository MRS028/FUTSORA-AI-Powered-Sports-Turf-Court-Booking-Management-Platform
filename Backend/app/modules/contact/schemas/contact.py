from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints, field_validator

from app.core.schemas import RequestModel, ShortText, TitleText
from app.modules.bookings.schemas.booking import VenueDateTime

MessageText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=10, max_length=2000)
]


class ContactCreate(RequestModel):
    name: ShortText
    email: EmailStr
    subject: TitleText
    message: MessageText

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class ContactStatusUpdate(RequestModel):
    status: Literal["new", "handled"]


class ContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    subject: str
    message: str
    user_id: int | None
    status: str
    created_at: VenueDateTime


class ContactReceived(BaseModel):
    message: str
