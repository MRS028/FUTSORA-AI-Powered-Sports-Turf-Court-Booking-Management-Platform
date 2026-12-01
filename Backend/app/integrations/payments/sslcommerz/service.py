"""Turns SSLCommerz requests and responses into our own simple objects."""

import logging
from decimal import Decimal

from pydantic import ValidationError

from app.core.config import Settings
from app.integrations.payments.sslcommerz.client import SSLCommerzClient
from app.integrations.payments.sslcommerz.exceptions import (
    PaymentNotConfiguredError,
    SSLCommerzRejectedError,
    SSLCommerzUnavailableError,
)
from app.integrations.payments.sslcommerz.schemas import (
    CheckoutRequest,
    CheckoutSession,
    RefundResult,
    ValidationResult,
)

logger = logging.getLogger(__name__)


class SSLCommerzGateway:
    def __init__(
        self,
        client: SSLCommerzClient,
        success_url: str,
        fail_url: str,
        cancel_url: str,
        ipn_url: str | None,
    ) -> None:
        self.client = client
        self.success_url = success_url
        self.fail_url = fail_url
        self.cancel_url = cancel_url
        self.ipn_url = ipn_url

    async def create_checkout(self, request: CheckoutRequest) -> CheckoutSession:
        fields = {
            "total_amount": str(request.amount),
            "currency": request.currency,
            "tran_id": request.transaction_id,
            "success_url": self.success_url,
            "fail_url": self.fail_url,
            "cancel_url": self.cancel_url,
            "product_name": request.product_name,
            "product_category": "sports-booking",
            "product_profile": "non-physical-goods",
            "shipping_method": "NO",
            "cus_name": request.customer_name[:50],
            "cus_email": request.customer_email[:50],
            "cus_phone": request.customer_phone,
            # we do not collect customer addresses, so the venue location is sent
            "cus_add1": request.address[:50],
            "cus_city": request.city[:50],
            "cus_postcode": "1000",
            "cus_country": "Bangladesh",
        }
        if self.ipn_url:
            fields["ipn_url"] = self.ipn_url

        body = await self.client.create_session(fields)
        url = body.get("GatewayPageURL")
        session_key = body.get("sessionkey")
        if body.get("status") != "SUCCESS" or not url or not session_key:
            logger.warning("SSLCommerz refused a session: %s", body.get("failedreason"))
            raise SSLCommerzRejectedError()
        return CheckoutSession(checkout_url=url, session_key=session_key)

    async def validate(self, val_id: str) -> ValidationResult:
        body = await self.client.validate(val_id)
        return self._parse(body)

    async def find_successful_val_ids(self, transaction_id: str) -> list[str]:
        """Ask the gateway which attempts of this transaction succeeded."""
        body = await self.client.query_transaction(transaction_id)
        if body.get("APIConnect") != "DONE":
            logger.warning("SSLCommerz transaction query: %s", body.get("APIConnect"))
            raise SSLCommerzUnavailableError()
        return [
            attempt["val_id"]
            for attempt in body.get("element") or []
            if attempt.get("status") in ("VALID", "VALIDATED") and attempt.get("val_id")
        ]

    async def request_refund(
        self, bank_transaction_id: str, refund_id: str, amount: Decimal, remarks: str
    ) -> RefundResult:
        body = await self.client.request_refund(
            bank_transaction_id, refund_id, str(amount), remarks[:255]
        )
        return self._parse_refund(body)

    async def check_refund(self, reference: str) -> RefundResult:
        body = await self.client.query_refund(reference)
        return self._parse_refund(body)

    def _parse_refund(self, body: dict) -> RefundResult:
        # APIConnect DONE chara gateway request ta nei i ni
        if body.get("APIConnect") != "DONE" or not body.get("status"):
            return RefundResult(status="failed", error=str(body.get("APIConnect") or "no answer"))
        return RefundResult(
            status=str(body["status"]).lower(),
            reference=body.get("refund_ref_id") or None,
            error=body.get("errorReason") or None,
        )

    def _parse(self, body: dict) -> ValidationResult:
        # empty strings from the gateway are treated as missing values
        cleaned = {key: value for key, value in body.items() if value != ""}
        try:
            return ValidationResult.model_validate(cleaned)
        except ValidationError:
            logger.warning("SSLCommerz sent a validation response we cannot read")
            raise SSLCommerzUnavailableError() from None


def build_gateway(settings: Settings) -> SSLCommerzGateway:
    required = (
        settings.sslcommerz_base_url,
        settings.sslcommerz_store_id,
        settings.sslcommerz_store_password,
        settings.payment_success_url,
        settings.payment_fail_url,
        settings.payment_cancel_url,
    )
    if not all(required):
        raise PaymentNotConfiguredError()

    assert settings.sslcommerz_store_password is not None
    client = SSLCommerzClient(
        base_url=str(settings.sslcommerz_base_url),
        store_id=str(settings.sslcommerz_store_id),
        store_password=settings.sslcommerz_store_password.get_secret_value(),
    )
    return SSLCommerzGateway(
        client,
        success_url=str(settings.payment_success_url),
        fail_url=str(settings.payment_fail_url),
        cancel_url=str(settings.payment_cancel_url),
        ipn_url=settings.payment_ipn_url,
    )
