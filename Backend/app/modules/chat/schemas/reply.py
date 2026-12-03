from pydantic import BaseModel, Field


class BookingProposal(BaseModel):
    """A booking the assistant prepared. Nothing is booked until the user presses Confirm.

    The values are only for showing. The confirm button calls POST /bookings, which checks the
    slot and calculates the price again on the server.
    """

    court_id: int
    court: str
    venue: str
    venue_id: int
    terms_required: bool  # the venue has terms the user must accept before booking
    start_at: str  # venue local time, YYYY-MM-DDTHH:MM
    end_at: str
    total_bdt: str
    advance_to_pay_bdt: str


class ChatResponse(BaseModel):
    answer: str
    tools_used: list[str] = Field(default_factory=list)
    # true when the user asked for something that needs a login (booking, own bookings)
    login_required: bool = False
    booking_proposal: BookingProposal | None = None
