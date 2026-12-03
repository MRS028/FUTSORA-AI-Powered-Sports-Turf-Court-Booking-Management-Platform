from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import ADMIN_ONLY, AdminUser, CurrentUser
from app.core.pagination import Page, Pagination
from app.modules.payments.dependencies import (
    GatewayDep,
    OptionalGatewayDep,
    PaymentServiceDep,
    RefundServiceDep,
    ReviewServiceDep,
)
from app.modules.payments.models import Payment, Refund, RefundStatus
from app.modules.payments.schemas.payment import PaymentResponse
from app.modules.payments.schemas.refund import (
    MyRefundResponse,
    MyRefundSummary,
    RefundQuote,
    RefundRequest,
    RefundResponse,
    RefundUpdate,
    ReviewRequest,
)

# refunds of one payment
payment_router = APIRouter(prefix="/payments", tags=["refunds"])
refund_router = APIRouter(prefix="/refunds", tags=["refunds"], dependencies=ADMIN_ONLY)
# the refunds of the signed in user
my_router = APIRouter(prefix="/my-refunds", tags=["refunds"])
admin_router = APIRouter(prefix="/admin", tags=["admin: payments"], dependencies=ADMIN_ONLY)


@my_router.get("", response_model=Page[MyRefundResponse])
async def my_refunds(
    user: CurrentUser,
    service: RefundServiceDep,
    params: Pagination,
    refund_status: Annotated[RefundStatus | None, Query(alias="status")] = None,
) -> Page[MyRefundResponse]:
    items, total = await service.list_for_user(user, params, refund_status)
    return Page[MyRefundResponse].create(items, total, params)


@my_router.get("/summary", response_model=MyRefundSummary)
async def my_refund_summary(user: CurrentUser, service: RefundServiceDep) -> MyRefundSummary:
    return await service.summary_for_user(user)


@payment_router.get(
    "/{payment_id}/refund-quote", response_model=RefundQuote, dependencies=ADMIN_ONLY
)
async def refund_quote(payment_id: int, service: RefundServiceDep) -> RefundQuote:
    return await service.quote(payment_id)


@payment_router.post(
    "/{payment_id}/refund", response_model=RefundResponse, status_code=status.HTTP_201_CREATED
)
async def request_refund(
    payment_id: int,
    data: RefundRequest,
    admin: AdminUser,
    service: RefundServiceDep,
    gateway: OptionalGatewayDep,
) -> Refund:
    return await service.request_refund(admin, payment_id, data, gateway)


@payment_router.get("/{payment_id}/refunds", response_model=Page[RefundResponse])
async def payment_refunds(
    payment_id: int,
    user: CurrentUser,
    payments: PaymentServiceDep,
    service: RefundServiceDep,
    params: Pagination,
) -> Page[RefundResponse]:
    await payments.get_payment(user, payment_id)  # a player may see only own refunds
    refunds, total = await service.list_for_payment(payment_id, params)
    return Page[RefundResponse].create(refunds, total, params)


@refund_router.post("/{refund_id}/sync", response_model=RefundResponse)
async def synchronize_refund(
    refund_id: int, service: RefundServiceDep, gateway: GatewayDep
) -> Refund:
    return await service.synchronize(refund_id, gateway)


@refund_router.patch("/{refund_id}", response_model=RefundResponse)
async def update_refund(refund_id: int, data: RefundUpdate, service: RefundServiceDep) -> Refund:
    return await service.update_unknown(refund_id, data)


@admin_router.get("/refunds", response_model=Page[RefundResponse])
async def list_refunds(
    service: RefundServiceDep, params: Pagination, status: RefundStatus | None = None
) -> Page[RefundResponse]:
    refunds, total = await service.list_refunds(params, status)
    return Page[RefundResponse].create(refunds, total, params)


@admin_router.get("/payments/attention", response_model=Page[PaymentResponse])
async def payments_needing_attention(
    service: ReviewServiceDep, params: Pagination
) -> Page[PaymentResponse]:
    """Payments in review, waiting for a refund, or pending for too long."""
    payments, total = await service.needing_attention(params)
    return Page[PaymentResponse].create(payments, total, params)


@admin_router.post("/payments/{payment_id}/review", response_model=PaymentResponse)
async def review_payment(
    payment_id: int,
    data: ReviewRequest,
    service: ReviewServiceDep,
    gateway: OptionalGatewayDep,
) -> Payment:
    return await service.review(payment_id, data.accept, gateway)
