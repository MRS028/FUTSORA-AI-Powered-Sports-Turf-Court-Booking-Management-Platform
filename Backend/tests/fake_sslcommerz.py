"""A stand-in for the SSLCommerz servers. No real credentials or network are used."""

from urllib.parse import parse_qs

import httpx

from app.integrations.payments.sslcommerz.client import (
    SESSION_PATH,
    VALIDATION_PATH,
    SSLCommerzClient,
)
from app.integrations.payments.sslcommerz.service import SSLCommerzGateway

STORE_PASSWORD = "fake-store-password"


class FakeSSLCommerz:
    def __init__(self) -> None:
        self.sessions: dict[str, dict[str, str]] = {}  # tran_id -> posted fields
        self.validations: dict[str, dict[str, str]] = {}  # val_id -> validation answer
        self.down = False
        self.refuse_session = False
        self.validation_calls = 0
        self.refund_requests: list[dict[str, str]] = []
        self.refund_answer = "success"  # what the refund request returns
        self.refund_state = "processing"  # what the refund status query returns
        self.refund_down = False

    def pay(self, transaction_id: str, val_id: str = "VAL1", **changes: str) -> str:
        """Pretend the customer paid; changes override fields of the validation answer."""
        amount = self.sessions[transaction_id]["total_amount"]
        self.validations[val_id] = {
            "status": "VALID",
            "tran_id": transaction_id,
            "val_id": val_id,
            "amount": amount,
            "currency_type": "BDT",
            "currency_amount": amount,
            "bank_tran_id": f"BANK-{val_id}",
            "card_type": "BKASH-BKash",
            "risk_level": "0",
            **changes,
        }
        return val_id

    def handle(self, request: httpx.Request) -> httpx.Response:
        if self.down:
            raise httpx.ConnectError("gateway is down", request=request)

        path = request.url.path
        params = dict(request.url.params)
        if path == SESSION_PATH:
            return self._create_session(request)
        if path == VALIDATION_PATH:
            self.validation_calls += 1
            answer = self.validations.get(params["val_id"], {"status": "INVALID_TRANSACTION"})
            return httpx.Response(200, json=answer)

        if "refund_amount" in params:
            if self.refund_down:
                raise httpx.ReadTimeout("no answer", request=request)
            self.refund_requests.append(params)
            number = len(self.refund_requests)
            return httpx.Response(
                200,
                json={
                    "APIConnect": "DONE",
                    "status": self.refund_answer,
                    "refund_ref_id": f"REF{number}",
                },
            )
        if "refund_ref_id" in params:
            return httpx.Response(200, json={"APIConnect": "DONE", "status": self.refund_state})

        # transaction query
        found = [v for v in self.validations.values() if v["tran_id"] == params["tran_id"]]
        return httpx.Response(200, json={"APIConnect": "DONE", "element": found})

    def _create_session(self, request: httpx.Request) -> httpx.Response:
        fields = {key: value[0] for key, value in parse_qs(request.content.decode()).items()}
        if self.refuse_session:
            return httpx.Response(200, json={"status": "FAILED", "failedreason": "bad store"})
        self.sessions[fields["tran_id"]] = fields
        return httpx.Response(
            200,
            json={
                "status": "SUCCESS",
                "sessionkey": "SESSION123",
                "GatewayPageURL": "https://sandbox.sslcommerz.com/checkout/SESSION123",
            },
        )

    def gateway(self) -> SSLCommerzGateway:
        client = SSLCommerzClient(
            "https://sandbox.sslcommerz.com",
            "fakestore",
            STORE_PASSWORD,
            transport=httpx.MockTransport(self.handle),
        )
        return SSLCommerzGateway(
            client,
            success_url="http://test/success",
            fail_url="http://test/fail",
            cancel_url="http://test/cancel",
            ipn_url=None,
        )
