from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import CurrentUser, require_role
from app.core.pagination import Page, Pagination
from app.modules.bookings.dependencies import (
    AvailabilityServiceDep,
    BookingServiceDep,
    InvoiceServiceDep,
    PricingServiceDep,
)
from app.modules.bookings.models import Booking
from app.modules.bookings.repositories.booking_repository import BookingFilters
from app.modules.bookings.schemas.booking import (
    BookingCreate,
    BookingResponse,
    QuoteRequest,
    QuoteResponse,
    SlotResponse,
    StatusUpdate,
)
from app.modules.bookings.schemas.invoice import InvoiceResponse
from app.modules.payments.dependencies import OptionalGatewayDep, RefundServiceDep
from app.modules.users.models import UserRole

router = APIRouter(prefix="/bookings", tags=["bookings"])
# lives under /courts because it describes a court
slot_router = APIRouter(prefix="/courts", tags=["bookings"])


@slot_router.get("/{court_id}/slots", response_model=list[SlotResponse])
async def court_slots(
    court_id: int,
    service: AvailabilityServiceDep,
    day: Annotated[date, Query(alias="date", description="business day, e.g. 2027-01-05")],
) -> list[SlotResponse]:
    return await service.day_availability(court_id, day)


@router.post("/quote", response_model=QuoteResponse)
async def quote(data: QuoteRequest, user: CurrentUser, service: PricingServiceDep) -> QuoteResponse:
    return await service.quote(data.court_id, data.start_at, data.end_at, user.id)


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def create_booking(
    data: BookingCreate, user: CurrentUser, service: BookingServiceDep
) -> Booking:
    return await service.create_booking(user, data)


@router.get("", response_model=Page[BookingResponse])
async def list_bookings(
    user: CurrentUser,
    service: BookingServiceDep,
    params: Pagination,
    filters: Annotated[BookingFilters, Query()],
) -> Page[BookingResponse]:
    """Players see their own history. Staff and admin see every booking."""
    bookings, total = await service.list_bookings(user, params, filters)
    return Page[BookingResponse].create(bookings, total, params)


@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(booking_id: int, user: CurrentUser, service: BookingServiceDep) -> Booking:
    return await service.get_booking(user, booking_id)


@router.get("/{booking_id}/invoice", response_model=InvoiceResponse)
async def get_invoice(
    booking_id: int,
    user: CurrentUser,
    service: BookingServiceDep,
    invoices: InvoiceServiceDep,
) -> InvoiceResponse:
    """The invoice of one booking. Only its owner, staff or admin may read it."""
    booking = await service.get_booking(user, booking_id)  # 403/404 here
    return await invoices.build(booking)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: int,
    user: CurrentUser,
    service: BookingServiceDep,
    refunds: RefundServiceDep,
    gateway: OptionalGatewayDep,
) -> Booking:
    booking = await service.cancel_booking(user, booking_id)
    await refunds.refund_after_cancel(user, booking, gateway)  # online payments, per policy
    return booking


@router.patch(
    "/{booking_id}/status",
    response_model=BookingResponse,
    dependencies=[Depends(require_role(UserRole.ADMIN, UserRole.STAFF))],
)
async def change_status(booking_id: int, data: StatusUpdate, service: BookingServiceDep) -> Booking:
    return await service.change_status(booking_id, data.status)
