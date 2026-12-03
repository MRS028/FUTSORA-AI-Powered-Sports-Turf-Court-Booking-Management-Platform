import asyncio
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.modules.payments.dependencies import get_gateway, get_optional_gateway
from app.modules.users.models import UserRole
from tests.fake_sslcommerz import STORE_PASSWORD, FakeSSLCommerz

PAYMENTS = "/api/v1/payments"
BOOKINGS = "/api/v1/bookings"
ADMIN = "/api/v1/admin"


@pytest.fixture
def sslcommerz(app) -> FakeSSLCommerz:
    fake = FakeSSLCommerz()
    app.dependency_overrides[get_gateway] = fake.gateway
    app.dependency_overrides[get_optional_gateway] = fake.gateway
    return fake


class Shop:
    """One venue (30% advance, 80% refund, 24h window) with a 1000 BDT booking."""

    def __init__(self, api, headers, sslcommerz) -> None:
        self.api = api
        self.headers = headers
        self.sslcommerz = sslcommerz
        self.venue_id = 0
        self.booking_id = 0
        self.payments_made = 0

    async def set_policy(self, window_hours: int = 24) -> None:
        await self.api.put(
            f"/api/v1/venues/{self.venue_id}/policy",
            headers=self.headers["admin"],
            json={
                "advance_percent": "30",
                "cancellation_window_hours": window_hours,
                "refund_percent": "80",
                "hold_minutes": 15,
            },
        )

    async def start_online(self, payment_type: str) -> dict:
        response = await self.api.post(
            f"{PAYMENTS}/initialize",
            headers=self.headers["player"],
            json={"booking_id": self.booking_id, "payment_type": payment_type},
        )
        assert response.status_code == 201, response.text
        return response.json()

    async def finish_online(self, checkout: dict, **changes: str) -> None:
        self.payments_made += 1
        val_id = self.sslcommerz.pay(
            checkout["transaction_id"], f"VAL{self.payments_made}", **changes
        )
        await self.api.post(
            f"{PAYMENTS}/sslcommerz/ipn",
            data={"tran_id": checkout["transaction_id"], "val_id": val_id, "status": "VALID"},
        )

    async def pay_online(self, payment_type: str = "advance", **changes: str) -> int:
        checkout = await self.start_online(payment_type)
        await self.finish_online(checkout, **changes)
        return checkout["payment_id"]

    async def pay_offline(self, amount: str) -> int:
        response = await self.api.post(
            f"{BOOKINGS}/{self.booking_id}/payments",
            headers=self.headers["staff"],
            json={"amount": amount, "method": "cash"},
        )
        return response.json()["id"]

    async def cancel(self, who: str = "admin") -> None:
        response = await self.api.post(
            f"{BOOKINGS}/{self.booking_id}/cancel", headers=self.headers[who]
        )
        assert response.status_code == 200, response.text

    async def refund(self, payment_id: int, who: str = "admin", **body):
        return await self.api.post(
            f"{PAYMENTS}/{payment_id}/refund",
            headers=self.headers[who],
            json={"reason": "Customer cancelled", **body},
        )

    async def payment(self, payment_id: int) -> dict:
        url = f"{PAYMENTS}/{payment_id}"
        return (await self.api.get(url, headers=self.headers["admin"])).json()

    async def sync_refund(self, refund_id: int):
        return await self.api.post(
            f"/api/v1/refunds/{refund_id}/sync", headers=self.headers["admin"]
        )


@pytest.fixture
async def shop(api, create_user, auth_headers, sslcommerz) -> Shop:
    users = {
        "admin": await create_user("admin@example.com", role=UserRole.ADMIN),
        "staff": await create_user("staff@example.com", role=UserRole.STAFF),
        "player": await create_user("player@example.com"),
        "other": await create_user("other@example.com"),
    }
    shop = Shop(api, {name: auth_headers(user) for name, user in users.items()}, sslcommerz)
    admin = shop.headers["admin"]
    venue = await api.post(
        "/api/v1/venues",
        headers=admin,
        json={
            "name": "Demo Arena",
            "area": "Uttara",
            "address": "Road 1",
            "open_time": "06:00",
            "close_time": "23:00",
            "slot_minutes": 60,
        },
    )
    shop.venue_id = venue.json()["id"]
    await shop.set_policy()
    # these tests refund by hand; the automatic refund has its own tests below
    await api.patch(
        "/api/v1/admin/settings", headers=admin, json={"values": {"auto_refund_on_cancel": False}}
    )
    court = await api.post(
        "/api/v1/courts",
        headers=admin,
        json={
            "venue_id": shop.venue_id,
            "name": "Court A",
            "sport_type": "futsal",
            "capacity": 12,
            "base_price": "1000",
        },
    )
    day = (date.today() + timedelta(days=7)).isoformat()
    booking = await api.post(
        BOOKINGS,
        headers=shop.headers["player"],
        json={
            "court_id": court.json()["id"],
            "start_at": f"{day}T10:00:00+06:00",
            "end_at": f"{day}T11:00:00+06:00",
        },
    )
    shop.booking_id = booking.json()["id"]
    return shop


async def test_refund_follows_the_venue_policy_and_waits_for_the_gateway(shop, sslcommerz):
    payment_id = await shop.pay_online()  # 300 BDT advance
    await shop.cancel("player")

    quote = await shop.api.get(
        f"{PAYMENTS}/{payment_id}/refund-quote", headers=shop.headers["admin"]
    )
    assert quote.json()["policy_amount"] == "240.00"  # 80% of 300
    assert quote.json()["refundable_amount"] == "300.00"

    refund = await shop.refund(payment_id)

    assert refund.status_code == 201, refund.text
    assert refund.json()["amount"] == "240.00"
    # the gateway only accepted the request, so nothing is "refunded" yet
    assert refund.json()["status"] == "processing"
    assert (await shop.payment(payment_id))["status"] == "paid"
    assert sslcommerz.refund_requests[0]["bank_tran_id"] == "BANK-VAL1"

    still = await shop.sync_refund(refund.json()["id"])
    assert still.json()["status"] == "processing"

    sslcommerz.refund_state = "refunded"
    done = await shop.sync_refund(refund.json()["id"])
    assert done.json()["status"] == "refunded"
    assert (await shop.payment(payment_id))["status"] == "partially_refunded"


async def test_full_refund_marks_the_payment_refunded(shop):
    payment_id = await shop.pay_offline("300")
    await shop.cancel()

    refund = await shop.refund(payment_id, amount="300")

    # cash is returned by hand, so it is refunded immediately
    assert refund.json()["status"] == "refunded"
    assert (await shop.payment(payment_id))["status"] == "refunded"
    assert (await shop.refund(payment_id, amount="1")).status_code == 422


async def test_more_than_the_payment_cannot_be_refunded(shop):
    payment_id = await shop.pay_online()
    await shop.cancel()

    assert (await shop.refund(payment_id, amount="301")).status_code == 422
    assert (await shop.refund(payment_id, amount="200")).status_code == 201
    # 200 is still waiting at the gateway, so only 100 is left
    assert (await shop.refund(payment_id, amount="101")).status_code == 422
    assert (await shop.refund(payment_id, amount="100")).status_code == 201


async def test_two_admins_cannot_refund_the_same_money(shop, sslcommerz):
    payment_id = await shop.pay_online()
    await shop.cancel()

    results = await asyncio.gather(
        shop.refund(payment_id, amount="300"), shop.refund(payment_id, amount="300")
    )

    assert sorted(result.status_code for result in results) == [201, 422]
    assert len(sslcommerz.refund_requests) == 1


async def test_late_cancellation_gets_nothing_unless_admin_overrides(shop):
    await shop.set_policy(window_hours=720)  # the booking is closer than 30 days
    payment_id = await shop.pay_online()
    await shop.cancel("admin")

    by_policy = await shop.refund(payment_id)
    override = await shop.refund(payment_id, amount="150", reason="Rain, venue closed")

    assert by_policy.status_code == 422
    assert override.status_code == 201
    assert override.json()["amount"] == "150.00"


async def test_active_booking_cannot_be_refunded(shop):
    payment_id = await shop.pay_online()

    assert (await shop.refund(payment_id, amount="100")).status_code == 422


async def test_only_admin_can_refund(shop):
    payment_id = await shop.pay_online()
    await shop.cancel()

    assert (await shop.refund(payment_id, who="staff")).status_code == 403
    assert (await shop.refund(payment_id, who="player")).status_code == 403


async def test_player_sees_only_own_refunds(shop):
    payment_id = await shop.pay_online()
    await shop.cancel()
    await shop.refund(payment_id)
    url = f"{PAYMENTS}/{payment_id}/refunds"

    own = await shop.api.get(url, headers=shop.headers["player"])
    other = await shop.api.get(url, headers=shop.headers["other"])

    assert own.json()["total"] == 1
    assert other.status_code == 403


async def test_gateway_refusal_marks_the_refund_failed(shop, sslcommerz):
    payment_id = await shop.pay_online()
    await shop.cancel()
    sslcommerz.refund_answer = "failed"

    refund = await shop.refund(payment_id)

    assert refund.json()["status"] == "failed"
    sslcommerz.refund_answer = "success"
    assert (await shop.refund(payment_id)).status_code == 201  # may try again


async def test_unknown_result_blocks_a_second_refund(shop, sslcommerz):
    payment_id = await shop.pay_online()
    await shop.cancel()
    sslcommerz.refund_down = True

    refund = (await shop.refund(payment_id, amount="300")).json()
    sslcommerz.refund_down = False
    second = await shop.refund(payment_id, amount="300")
    sync = await shop.sync_refund(refund["id"])

    assert refund["status"] == "requested"
    assert STORE_PASSWORD not in str(refund)
    assert second.status_code == 422
    assert sync.status_code == 409

    # the admin finds the reference in the merchant panel, the gateway still has to confirm
    url = f"/api/v1/refunds/{refund['id']}"
    admin = shop.headers["admin"]
    linked = await shop.api.patch(url, headers=admin, json={"gateway_reference": "REF-PANEL"})
    assert linked.json()["status"] == "processing"

    sslcommerz.refund_state = "refunded"
    assert (await shop.sync_refund(refund["id"])).json()["status"] == "refunded"
    assert (await shop.payment(payment_id))["status"] == "refunded"
    again = await shop.api.patch(url, headers=admin, json={"mark_failed": True})
    assert again.status_code == 409


async def test_unclear_gateway_status_is_not_treated_as_success(shop, sslcommerz):
    payment_id = await shop.pay_online()
    await shop.cancel()
    refund = (await shop.refund(payment_id)).json()
    sslcommerz.refund_state = "cancelled"

    synced = await shop.sync_refund(refund["id"])

    assert synced.json()["status"] == "processing"
    assert (await shop.payment(payment_id))["status"] == "paid"


async def test_double_payment_refunds_only_the_extra_money(shop):
    first = await shop.start_online("full")
    second = await shop.start_online("full")
    await shop.finish_online(first)
    await shop.finish_online(second)  # the customer paid twice
    extra_id = second["payment_id"]

    listed = await shop.api.get(f"{ADMIN}/payments/attention", headers=shop.headers["admin"])
    refund = await shop.refund(extra_id)

    assert [item["id"] for item in listed.json()["items"]] == [extra_id]
    assert Decimal(refund.json()["amount"]) == Decimal("1000")
    assert (await shop.refund(first["payment_id"])).status_code == 422


@pytest.mark.parametrize(
    "accept, status, booking", [(True, "paid", "confirmed"), (False, "failed", "pending")]
)
async def test_admin_reviews_a_high_risk_payment(shop, accept, status, booking):
    payment_id = await shop.pay_online(risk_level="1")
    assert (await shop.payment(payment_id))["status"] == "processing"
    url = f"{ADMIN}/payments/{payment_id}/review"

    reviewed = await shop.api.post(url, headers=shop.headers["admin"], json={"accept": accept})
    again = await shop.api.post(url, headers=shop.headers["admin"], json={"accept": accept})

    assert reviewed.json()["status"] == status
    assert again.status_code == 409
    current = await shop.api.get(f"{BOOKINGS}/{shop.booking_id}", headers=shop.headers["player"])
    assert current.json()["status"] == booking


async def test_wrong_amount_can_never_be_accepted(shop):
    payment_id = await shop.pay_online(amount="10.00", currency_amount="10.00")

    response = await shop.api.post(
        f"{ADMIN}/payments/{payment_id}/review",
        headers=shop.headers["admin"],
        json={"accept": True},
    )

    assert response.status_code == 422


@pytest.mark.parametrize("path", ["/refunds", "/payments/attention"])
async def test_reconciliation_is_admin_only(shop, path):
    response = await shop.api.get(f"{ADMIN}{path}", headers=shop.headers["staff"])

    assert response.status_code == 403


# ---- automatic refund after a cancel ----


async def turn_auto_refund_on(shop) -> None:
    await shop.api.patch(
        "/api/v1/admin/settings",
        headers=shop.headers["admin"],
        json={"values": {"auto_refund_on_cancel": True}},
    )


async def refunds_of(shop, payment_id: int) -> list[dict]:
    response = await shop.api.get(f"{PAYMENTS}/{payment_id}/refunds", headers=shop.headers["admin"])
    return response.json()["items"]


async def test_cancel_asks_the_gateway_for_the_policy_refund(shop, sslcommerz):
    await turn_auto_refund_on(shop)
    payment_id = await shop.pay_online()  # 300 BDT advance

    await shop.cancel("player")  # the helper checks the answer is 200

    items = await refunds_of(shop, payment_id)
    assert [item["amount"] for item in items] == ["240.00"]  # 80% of 300
    assert items[0]["status"] == "processing"  # not "refunded" until the gateway says so
    assert len(sslcommerz.refund_requests) == 1


async def test_late_cancel_is_left_to_a_person(shop):
    await turn_auto_refund_on(shop)
    await shop.set_policy(window_hours=720)
    payment_id = await shop.pay_online()

    await shop.cancel("admin")  # a player may not cancel this late, an admin may

    assert await refunds_of(shop, payment_id) == []


async def test_cash_payment_is_never_refunded_automatically(shop):
    await turn_auto_refund_on(shop)
    payment_id = await shop.pay_offline("300")

    await shop.cancel("admin")

    assert await refunds_of(shop, payment_id) == []


async def test_cancel_still_works_when_the_gateway_refuses(shop, sslcommerz):
    await turn_auto_refund_on(shop)
    payment_id = await shop.pay_online()
    sslcommerz.refund_answer = "failed"

    await shop.cancel("player")

    booking = await shop.api.get(f"{BOOKINGS}/{shop.booking_id}", headers=shop.headers["player"])
    assert booking.json()["status"] == "cancelled"
    assert all(item["status"] == "failed" for item in await refunds_of(shop, payment_id))


async def test_the_setting_turns_it_off(shop):
    payment_id = await shop.pay_online()  # the fixture switched the setting off

    await shop.cancel("player")

    assert await refunds_of(shop, payment_id) == []


# ---- "My refunds" for the customer ----

MY = "/api/v1/my-refunds"


async def test_player_sees_own_refunds_with_booking_details(shop, sslcommerz):
    payment_id = await shop.pay_online()  # 300 BDT advance
    await shop.cancel("player")
    await shop.refund(payment_id)  # 240 BDT by policy, processing

    mine = await shop.api.get(MY, headers=shop.headers["player"])

    assert mine.status_code == 200
    item = mine.json()["items"][0]
    assert mine.json()["total"] == 1
    assert item["amount"] == "240.00" and item["status"] == "processing"
    assert item["payment_amount"] == "300.00"
    assert item["booking_id"] == shop.booking_id
    assert item["court"] == "Court A" and item["venue"] == "Demo Arena"


async def test_nobody_sees_the_refunds_of_someone_else(shop):
    payment_id = await shop.pay_online()
    await shop.cancel("player")
    await shop.refund(payment_id)

    other = await shop.api.get(MY, headers=shop.headers["other"])
    other_summary = await shop.api.get(f"{MY}/summary", headers=shop.headers["other"])

    assert other.json()["total"] == 0
    assert other_summary.json() == {"refunded": "0", "in_progress": "0", "failed": 0}
    assert (await shop.api.get(MY)).status_code == 401


async def test_summary_separates_done_in_progress_and_failed(shop, sslcommerz):
    payment_id = await shop.pay_online()
    await shop.cancel("player")
    refund = await shop.refund(payment_id, amount="100")  # processing
    sslcommerz.refund_state = "refunded"
    await shop.sync_refund(refund.json()["id"])  # now refunded
    await shop.refund(payment_id, amount="50")  # a second one, processing

    summary = (await shop.api.get(f"{MY}/summary", headers=shop.headers["player"])).json()

    assert Decimal(summary["refunded"]) == Decimal("100")
    assert Decimal(summary["in_progress"]) == Decimal("50")
    assert summary["failed"] == 0


async def test_status_filter_works(shop):
    payment_id = await shop.pay_online()
    await shop.cancel("player")
    await shop.refund(payment_id)

    done = await shop.api.get(MY, headers=shop.headers["player"], params={"status": "refunded"})
    open_ = await shop.api.get(MY, headers=shop.headers["player"], params={"status": "processing"})

    assert done.json()["total"] == 0
    assert open_.json()["total"] == 1
