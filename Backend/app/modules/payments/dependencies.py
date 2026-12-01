from typing import Annotated

from fastapi import Depends

from app.core.config import get_settings
from app.core.dependencies import DbSession
from app.integrations.payments.sslcommerz.exceptions import PaymentNotConfiguredError
from app.integrations.payments.sslcommerz.service import SSLCommerzGateway, build_gateway
from app.modules.payments.services.payment_service import PaymentService
from app.modules.payments.services.refund_service import RefundService
from app.modules.payments.services.review_service import ReviewService
from app.modules.payments.services.verification_service import VerificationService


def get_gateway() -> SSLCommerzGateway:
    return build_gateway(get_settings())


GatewayDep = Annotated[SSLCommerzGateway, Depends(get_gateway)]


def get_optional_gateway() -> SSLCommerzGateway | None:
    """For actions that also work for offline payments, where no gateway is needed."""
    try:
        return build_gateway(get_settings())
    except PaymentNotConfiguredError:
        return None


OptionalGatewayDep = Annotated[SSLCommerzGateway | None, Depends(get_optional_gateway)]


def get_payment_service(session: DbSession) -> PaymentService:
    return PaymentService(session)


def get_verification_service(session: DbSession, gateway: GatewayDep) -> VerificationService:
    return VerificationService(session, gateway)


PaymentServiceDep = Annotated[PaymentService, Depends(get_payment_service)]
VerificationServiceDep = Annotated[VerificationService, Depends(get_verification_service)]


def get_refund_service(session: DbSession) -> RefundService:
    return RefundService(session)


def get_review_service(session: DbSession) -> ReviewService:
    return ReviewService(session)


RefundServiceDep = Annotated[RefundService, Depends(get_refund_service)]
ReviewServiceDep = Annotated[ReviewService, Depends(get_review_service)]
