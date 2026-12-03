from pydantic import BaseModel, ConfigDict

from app.modules.bookings.schemas.booking import VenueDateTime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    title: str
    body: str
    link: str | None
    read_at: VenueDateTime | None
    created_at: VenueDateTime


class UnreadCount(BaseModel):
    unread: int
