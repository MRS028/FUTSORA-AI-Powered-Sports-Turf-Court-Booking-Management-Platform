from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import CurrentUser, require_role
from app.core.pagination import Page, Pagination
from app.modules.payments.dependencies import (
    GatewayDep,
    PaymentServiceDep,
    VerificationServiceDep,
)
from app.modules.payments.models import Payment
from app.modules.payments.repositories.payment_repository import PaymentFilters
from app.modules.payments.schemas.payment import (
    CheckoutResponse,
    InitializePaymentRequest,
    OfflinePaymentRequest,
    PaymentResponse,
)
from app.modules.users.models import UserRole

router = APIRouter(prefix="/payments", tags=["payments"])
# payments of one booking
booking_router = APIRouter(prefix="/bookings", tags=["payments"])


@router.post("/initialize", response_model=CheckoutResponse, status_code=status.HTTP_201_CREATED)
async def initialize(
    data: InitializePaymentRequest,
    user: CurrentUser,
    service: PaymentServiceDep,
    gateway: GatewayDep,
) -> CheckoutResponse:
    return await service.initialize(user, data, gateway)


# /history must be declared before /{payment_id}
@router.get("/history", response_model=Page[PaymentResponse])
async def history(
    user: CurrentUser,
    service: PaymentServiceDep,
    params: Pagination,
    filters: Annotated[PaymentFilters, Query()],
) -> Page[PaymentResponse]:
    payments, total = await service.list_payments(user, params, filters)
    return Page[PaymentResponse].create(payments, total, params)


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(payment_id: int, user: CurrentUser, service: PaymentServiceDep) -> Payment:
    return await service.get_payment(user, payment_id)


@router.post("/{payment_id}/sync", response_model=PaymentResponse)
async def synchronize(
    payment_id: int,
    user: CurrentUser,
    service: PaymentServiceDep,
    verification: VerificationServiceDep,
) -> Payment:
    payment = await service.get_payment(user, payment_id)  # ownership check
    return await verification.synchronize(payment)


@booking_router.get("/{booking_id}/payments", response_model=Page[PaymentResponse])
async def booking_payments(
    booking_id: int, user: CurrentUser, service: PaymentServiceDep, params: Pagination
) -> Page[PaymentResponse]:
    payments, total = await service.list_for_booking(user, booking_id, params)
    return Page[PaymentResponse].create(payments, total, params)


@booking_router.post(
    "/{booking_id}/payments",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(UserRole.ADMIN, UserRole.STAFF))],
)
async def record_offline_payment(
    booking_id: int, data: OfflinePaymentRequest, service: PaymentServiceDep
) -> Payment:
    return await service.record_offline(booking_id, data)
