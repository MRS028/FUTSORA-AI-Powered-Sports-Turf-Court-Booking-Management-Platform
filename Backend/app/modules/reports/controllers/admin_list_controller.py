"""Admin lists of all bookings and payments. They reuse the normal services."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import ADMIN_ONLY, AdminUser
from app.core.pagination import Page, Pagination
from app.modules.bookings.dependencies import BookingServiceDep
from app.modules.bookings.repositories.booking_repository import BookingFilters
from app.modules.bookings.schemas.booking import BookingResponse
from app.modules.payments.dependencies import PaymentServiceDep
from app.modules.payments.repositories.payment_repository import PaymentFilters
from app.modules.payments.schemas.payment import PaymentResponse

router = APIRouter(prefix="/admin", tags=["admin: records"], dependencies=ADMIN_ONLY)


@router.get("/bookings", response_model=Page[BookingResponse])
async def all_bookings(
    admin: AdminUser,
    service: BookingServiceDep,
    params: Pagination,
    filters: Annotated[BookingFilters, Query()],
) -> Page[BookingResponse]:
    bookings, total = await service.list_bookings(admin, params, filters)
    return Page[BookingResponse].create(bookings, total, params)


@router.get("/payments", response_model=Page[PaymentResponse])
async def all_payments(
    admin: AdminUser,
    service: PaymentServiceDep,
    params: Pagination,
    filters: Annotated[PaymentFilters, Query()],
) -> Page[PaymentResponse]:
    payments, total = await service.list_payments(admin, params, filters)
    return Page[PaymentResponse].create(payments, total, params)
