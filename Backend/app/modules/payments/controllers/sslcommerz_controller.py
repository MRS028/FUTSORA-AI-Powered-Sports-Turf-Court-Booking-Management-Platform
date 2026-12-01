"""Endpoints that SSLCommerz (or the customer's browser) calls. They have no login.

Nothing sent here is trusted; the verification service asks SSLCommerz itself.
"""

from urllib.parse import urlencode

from fastapi import APIRouter, Request, status
from fastapi.responses import RedirectResponse

from app.core.config import get_settings
from app.core.exceptions import BusinessRuleError, ExternalServiceError
from app.modules.payments.dependencies import VerificationServiceDep
from app.modules.payments.models import Payment, PaymentStatus
from app.modules.payments.schemas.payment import CallbackResponse
from app.modules.payments.services.verification_service import VerificationService

router = APIRouter(prefix="/payments/sslcommerz", tags=["payments: SSLCommerz callbacks"])


async def read_form(request: Request) -> tuple[str, str, str]:
    """Return tran_id, val_id and status from the posted form."""
    form = await request.form()
    transaction_id = str(form.get("tran_id", ""))[:30]
    val_id = str(form.get("val_id", ""))[:100]
    message_status = str(form.get("status", "")).upper()[:20]
    if not transaction_id:
        raise BusinessRuleError("tran_id is missing")
    return transaction_id, val_id, message_status


def browser_response(payment: Payment) -> RedirectResponse | CallbackResponse:
    """Send the customer back to the frontend, which then asks the API for the status."""
    frontend_url = get_settings().frontend_url
    if not frontend_url:
        return CallbackResponse(payment_id=payment.id, status=payment.status)

    query = urlencode({"payment_id": payment.id})
    return RedirectResponse(
        f"{frontend_url.rstrip('/')}/payment/result?{query}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/success", response_model=None)
async def success(
    request: Request, service: VerificationServiceDep
) -> RedirectResponse | CallbackResponse:
    transaction_id, val_id, _ = await read_form(request)
    if not val_id:
        raise BusinessRuleError("val_id is missing")
    try:
        payment = await service.confirm(transaction_id, val_id)
    except ExternalServiceError:
        # gateway down: IPN ba sync diye pore confirm hobe, ekhon status pending thakbe
        payment = await service.get_online_payment(transaction_id)
    return browser_response(payment)


@router.post("/fail", response_model=None)
async def fail(
    request: Request, service: VerificationServiceDep
) -> RedirectResponse | CallbackResponse:
    transaction_id, _, _ = await read_form(request)
    payment = await service.close_unpaid(transaction_id, PaymentStatus.FAILED)
    return browser_response(payment)


@router.post("/cancel", response_model=None)
async def cancel(
    request: Request, service: VerificationServiceDep
) -> RedirectResponse | CallbackResponse:
    transaction_id, _, _ = await read_form(request)
    payment = await service.close_unpaid(transaction_id, PaymentStatus.CANCELLED)
    return browser_response(payment)


@router.post("/ipn", response_model=CallbackResponse)
async def ipn(request: Request, service: VerificationServiceDep) -> CallbackResponse:
    transaction_id, val_id, message_status = await read_form(request)
    payment = await handle_ipn(service, transaction_id, val_id, message_status)
    return CallbackResponse(payment_id=payment.id, status=payment.status)


async def handle_ipn(
    service: VerificationService, transaction_id: str, val_id: str, message_status: str
) -> Payment:
    if message_status in ("VALID", "VALIDATED") and val_id:
        return await service.confirm(transaction_id, val_id)
    if message_status == "CANCELLED":
        return await service.close_unpaid(transaction_id, PaymentStatus.CANCELLED)
    if message_status in ("FAILED", "EXPIRED", "UNATTEMPTED"):
        return await service.close_unpaid(transaction_id, PaymentStatus.FAILED)
    raise BusinessRuleError("Unknown payment status")
