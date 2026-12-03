from decimal import Decimal

from pydantic import BaseModel

from app.modules.bookings.schemas.booking import VenueDateTime


class InvoiceParty(BaseModel):
    name: str
    email: str | None = None
    phone: str | None = None
    address: str | None = None


class InvoicePayment(BaseModel):
    paid_at: VenueDateTime | None
    payment_type: str
    method: str
    reference: str
    amount: Decimal
    status: str


class InvoiceResponse(BaseModel):
    invoice_number: str
    issued_at: VenueDateTime
    booking_id: int
    booking_status: str
    currency: str = "BDT"
    customer: InvoiceParty
    venue: InvoiceParty
    court: str
    sport: str
    start_at: VenueDateTime
    end_at: VenueDateTime
    slots: int
    slot_minutes: int
    total_price: Decimal
    amount_paid: Decimal
    refunded: Decimal
    balance_due: Decimal
    payments: list[InvoicePayment]
