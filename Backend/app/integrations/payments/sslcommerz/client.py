"""Raw HTTP calls to SSLCommerz. Source: https://developer.sslcommerz.com/doc/v4/"""

import logging
from typing import Any

import httpx

from app.integrations.payments.sslcommerz.exceptions import SSLCommerzUnavailableError

logger = logging.getLogger(__name__)

SESSION_PATH = "/gwprocess/v4/api.php"
VALIDATION_PATH = "/validator/api/validationserverAPI.php"
TRANSACTION_QUERY_PATH = "/validator/api/merchantTransIDvalidationAPI.php"
TIMEOUT_SECONDS = 15


class SSLCommerzClient:
    def __init__(
        self,
        base_url: str,
        store_id: str,
        store_password: str,
        transport: httpx.AsyncBaseTransport | None = None,  # tests use a fake transport
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.store_id = store_id
        self.store_password = store_password
        self.transport = transport

    async def create_session(self, fields: dict[str, str]) -> dict[str, Any]:
        data = {**fields, "store_id": self.store_id, "store_passwd": self.store_password}
        return await self._send("POST", SESSION_PATH, data=data)

    async def validate(self, val_id: str) -> dict[str, Any]:
        return await self._send("GET", VALIDATION_PATH, params=self._query(val_id=val_id))

    async def query_transaction(self, transaction_id: str) -> dict[str, Any]:
        params = self._query(tran_id=transaction_id)
        return await self._send("GET", TRANSACTION_QUERY_PATH, params=params)

    async def request_refund(
        self, bank_transaction_id: str, refund_id: str, amount: str, remarks: str
    ) -> dict[str, Any]:
        params = self._query(
            bank_tran_id=bank_transaction_id,
            refund_trans_id=refund_id,
            refund_amount=amount,
            refund_remarks=remarks,
        )
        return await self._send("GET", TRANSACTION_QUERY_PATH, params=params)

    async def query_refund(self, reference: str) -> dict[str, Any]:
        params = self._query(refund_ref_id=reference)
        return await self._send("GET", TRANSACTION_QUERY_PATH, params=params)

    def _query(self, **values: str) -> dict[str, str]:
        return {
            **values,
            "store_id": self.store_id,
            "store_passwd": self.store_password,
            "format": "json",
        }

    async def _send(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url, timeout=TIMEOUT_SECONDS, transport=self.transport
            ) as client:
                response = await client.request(method, path, **kwargs)
                response.raise_for_status()
                body = response.json()
        except (httpx.HTTPError, ValueError) as error:
            # error er vitore URL thake (password soho), tai sudhu error er type log kori
            logger.warning("SSLCommerz call to %s failed: %s", path, type(error).__name__)
            raise SSLCommerzUnavailableError() from None

        if not isinstance(body, dict):
            raise SSLCommerzUnavailableError()
        return body
