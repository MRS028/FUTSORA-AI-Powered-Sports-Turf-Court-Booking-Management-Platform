import asyncio
import logging
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import update

from app.modules.bookings.models import Booking
from app.modules.payments.dependencies import get_gateway
from app.modules.users.models import UserRole
from tests.fake_sslcommerz import STORE_PASSWORD, FakeSSLCommerz

PAYMENTS = "/api/v1/payments"
INITIALIZE = f"{PAYMENTS}/initialize"
CALLBACK = f"{PAYMENTS}/sslcommerz"


@pytest.fixture
def sslcommerz(app) -> FakeSSLCommerz:
    fake = FakeSSLCommerz()
    app.dependency_overrides[get_gateway] = fake.gateway
    return fake


@pytest.fixture
async def shop(api, create_user, auth_headers):
    """One pending booking of 1000 BDT with a 30% advance."""
    users = {
        "admin": await create_user("admin@example.com", role=UserRole.ADMIN),
        "staff": await create_user("staff@example.com", role=UserRole.STAFF),
        "player": await create_user("player@example.com"),
        "other": await create_user("other@example.com"),
    }
    headers = {name: auth_headers(user) for name, user in users.items()}
    admin = headers["admin"]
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
    await api.put(
        f"/api/v1/venues/{venue.json()['id']}/policy",
        headers=admin,
        json={
            "advance_percent": "30",
            "cancellation_window_hours": 24,
            "refund_percent": "80",
            "hold_minutes": 15,
        },
    )
    court = await api.post(
        "/api/v1/courts",
        headers=admin,
        json={
            "venue_id": venue.json()["id"],
            "name": "Court A",
            "sport_type": "futsal",
            "capacity": 12,
            "base_price": "1000",
        },
    )
    day = (date.today() + timedelta(days=7)).isoformat()
    booking = await api.post(
        "/api/v1/bookings",
        headers=headers["player"],
        json={
            "court_id": court.json()["id"],
            "start_at": f"{day}T10:00:00+06:00",
            "end_at": f"{day}T11:00:00+06:00",
        },
    )
    assert booking.status_code == 201, booking.text
    return {"headers": headers, "booking_id": booking.json()["id"]}


async def start(api, shop, payment_type: str = "advance", who: str = "player"):
    return await api.post(
        INITIALIZE,
        headers=shop["headers"][who],
        json={"booking_id": shop["booking_id"], "payment_type": payment_type},
    )


async def callback(api, kind: str, transaction_id: str, val_id: str = "", status: str = ""):
    form = {"tran_id": transaction_id, "val_id": val_id, "status": status}
    return await api.post(f"{CALLBACK}/{kind}", data=form)


async def get_booking(api, shop) -> dict:
    url = f"/api/v1/bookings/{shop['booking_id']}"
    return (await api.get(url, headers=shop["headers"]["player"])).json()


async def get_payment(api, shop, payment_id: int) -> dict:
    url = f"{PAYMENTS}/{payment_id}"
    return (await api.get(url, headers=shop["headers"]["player"])).json()


# ---- starting a payment ----


async def test_initialize_sends_the_server_calculated_amount(api, shop, sslcommerz):
    response = await start(api, shop)

    checkout = response.json()
    assert response.status_code == 201, response.text
    assert checkout["amount"] == "300.00"
    assert checkout["checkout_url"].startswith("https://sandbox.sslcommerz.com/")
    sent = sslcommerz.sessions[checkout["transaction_id"]]
    assert sent["total_amount"] == "300.00"
    assert sent["currency"] == "BDT"
    assert len(sent["tran_id"]) <= 30
    assert (await get_payment(api, shop, checkout["payment_id"]))["status"] == "pending"


async def test_client_cannot_choose_the_amount(api, shop, sslcommerz):
    response = await api.post(
        INITIALIZE,
        headers=shop["headers"]["player"],
        json={"booking_id": shop["booking_id"], "payment_type": "full", "amount": "10"},
    )

    assert response.status_code == 422


async def test_only_the_owner_or_staff_can_pay_a_booking(api, shop, sslcommerz):
    assert (await start(api, shop, who="other")).status_code == 403
    assert (await start(api, shop, who="staff")).status_code == 201


async def test_gateway_failure_is_recorded_and_reported(api, shop, sslcommerz):
    sslcommerz.down = True
    down = await start(api, shop)
    sslcommerz.down, sslcommerz.refuse_session = False, True
    refused = await start(api, shop)

    history = await api.get(f"{PAYMENTS}/history", headers=shop["headers"]["player"])
    assert down.status_code == 502
    assert refused.status_code == 400
    assert [item["status"] for item in history.json()["items"]] == ["failed", "failed"]
    assert STORE_PASSWORD not in down.text + refused.text


async def test_store_password_is_not_written_to_logs(api, shop, sslcommerz, caplog):
    checkout = (await start(api, shop)).json()
    val_id = sslcommerz.pay(checkout["transaction_id"])

    with caplog.at_level(logging.DEBUG, logger="app"):
        await callback(api, "success", checkout["transaction_id"], val_id)
        sslcommerz.down = True
        await start(api, shop)

    assert STORE_PASSWORD not in caplog.text


async def test_unconfigured_server_says_so(api, shop):
    response = await start(api, shop)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "PAYMENT_NOT_CONFIGURED"


# ---- verification ----


async def test_verified_payment_confirms_the_booking_then_balance(api, shop, sslcommerz):
    advance = (await start(api, shop)).json()
    val_id = sslcommerz.pay(advance["transaction_id"])

    response = await callback(api, "success", advance["transaction_id"], val_id)

    assert response.status_code == 200
    assert response.json()["status"] == "paid"
    booking = await get_booking(api, shop)
    assert booking["status"] == "confirmed"
    assert booking["advance_paid"] == "300.00"
    assert booking["hold_expires_at"] is None

    assert (await start(api, shop, "full")).status_code == 422
    balance = (await start(api, shop, "balance")).json()
    assert balance["amount"] == "700.00"
    val_id = sslcommerz.pay(balance["transaction_id"], "VAL2")
    await callback(api, "ipn", balance["transaction_id"], val_id, "VALID")

    assert (await get_booking(api, shop))["advance_paid"] == "1000.00"
    assert (await start(api, shop, "balance")).status_code == 422


async def test_repeated_callbacks_count_the_money_once(api, shop, sslcommerz):
    checkout = (await start(api, shop)).json()
    transaction_id = checkout["transaction_id"]
    val_id = sslcommerz.pay(transaction_id)

    await asyncio.gather(
        callback(api, "ipn", transaction_id, val_id, "VALID"),
        callback(api, "success", transaction_id, val_id),
    )
    again = await callback(api, "ipn", transaction_id, val_id, "VALID")

    assert again.status_code == 200
    assert sslcommerz.validation_calls == 1
    assert (await get_booking(api, shop))["advance_paid"] == "300.00"


async def test_fake_success_callback_changes_nothing(api, shop, sslcommerz):
    checkout = (await start(api, shop)).json()

    response = await callback(api, "success", checkout["transaction_id"], "MADE-UP", "VALID")

    assert response.json()["status"] == "pending"
    assert (await get_booking(api, shop))["status"] == "pending"


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"amount": "10.00", "currency_amount": "10.00"}, "amount_mismatch"),
        ({"currency_type": "USD"}, "currency_mismatch"),
        ({"risk_level": "1"}, "risk_review"),
    ],
)
async def test_suspicious_payment_waits_for_review(api, shop, sslcommerz, changes, reason):
    checkout = (await start(api, shop)).json()
    val_id = sslcommerz.pay(checkout["transaction_id"], **changes)

    await callback(api, "ipn", checkout["transaction_id"], val_id, "VALID")

    payment = await get_payment(api, shop, checkout["payment_id"])
    assert payment["status"] == "processing"
    assert payment["validation_status"] == reason
    assert (await get_booking(api, shop))["status"] == "pending"


async def test_val_id_of_another_payment_cannot_be_reused(api, shop, sslcommerz):
    first = (await start(api, shop)).json()
    second = (await start(api, shop)).json()
    val_id = sslcommerz.pay(first["transaction_id"])

    response = await callback(api, "success", second["transaction_id"], val_id)

    assert response.json()["status"] == "pending"


async def test_gateway_down_during_success_keeps_payment_pending_until_sync(api, shop, sslcommerz):
    checkout = (await start(api, shop)).json()
    sslcommerz.pay(checkout["transaction_id"])
    sslcommerz.down = True

    response = await callback(api, "success", checkout["transaction_id"], "VAL1")
    assert response.json()["status"] == "pending"

    sslcommerz.down = False
    synced = await api.post(
        f"{PAYMENTS}/{checkout['payment_id']}/sync", headers=shop["headers"]["player"]
    )
    assert synced.json()["status"] == "paid"


@pytest.mark.parametrize("kind, expected", [("fail", "failed"), ("cancel", "cancelled")])
async def test_fail_and_cancel(api, shop, sslcommerz, kind, expected):
    checkout = (await start(api, shop)).json()

    response = await callback(api, kind, checkout["transaction_id"])

    assert response.json()["status"] == expected


async def test_false_fail_message_cannot_hide_a_real_payment(api, shop, sslcommerz):
    checkout = (await start(api, shop)).json()
    sslcommerz.pay(checkout["transaction_id"])

    response = await callback(api, "fail", checkout["transaction_id"])

    assert response.json()["status"] == "paid"


async def test_money_for_a_cancelled_booking_is_marked_for_refund(
    api, shop, sslcommerz, session_factory
):
    checkout = (await start(api, shop)).json()
    async with session_factory() as session:
        past = datetime.now(UTC) - timedelta(minutes=1)
        await session.execute(update(Booking).values(hold_expires_at=past))
        await session.commit()
    assert (await get_booking(api, shop))["status"] == "cancelled"

    val_id = sslcommerz.pay(checkout["transaction_id"])
    await callback(api, "ipn", checkout["transaction_id"], val_id, "VALID")

    payment = await get_payment(api, shop, checkout["payment_id"])
    assert payment["status"] == "paid"
    assert payment["validation_status"] == "needs_refund"
    assert (await get_booking(api, shop))["status"] == "cancelled"


@pytest.mark.parametrize(
    "form, expected",
    [
        ({"tran_id": "FTunknown", "val_id": "V", "status": "VALID"}, 404),
        ({"val_id": "V", "status": "VALID"}, 422),
        ({"tran_id": "FTunknown", "status": "SOMETHING"}, 422),
    ],
)
async def test_bad_ipn_is_rejected(api, shop, sslcommerz, form, expected):
    assert (await api.post(f"{CALLBACK}/ipn", data=form)).status_code == expected


# ---- offline payments and history ----


async def offline(api, shop, amount: str, who: str = "staff"):
    return await api.post(
        f"/api/v1/bookings/{shop['booking_id']}/payments",
        headers=shop["headers"][who],
        json={"amount": amount, "method": "cash"},
    )


async def test_staff_records_offline_payments(api, shop):
    first = await offline(api, shop, "300")
    too_much = await offline(api, shop, "800")
    rest = await offline(api, shop, "700")

    assert first.status_code == 201
    assert first.json()["gateway"] == "offline"
    assert first.json()["payment_type"] == "advance"
    assert too_much.status_code == 422
    assert rest.json()["payment_type"] == "balance"
    booking = await get_booking(api, shop)
    assert booking["status"] == "confirmed"
    assert booking["advance_paid"] == "1000.00"


async def test_players_cannot_record_offline_payments(api, shop):
    assert (await offline(api, shop, "1000", who="player")).status_code == 403


async def test_payment_history_is_private(api, shop):
    payment_id = (await offline(api, shop, "300")).json()["id"]
    player, other, staff = (shop["headers"][name] for name in ("player", "other", "staff"))
    booking_url = f"/api/v1/bookings/{shop['booking_id']}/payments"

    mine = await api.get(f"{PAYMENTS}/history", headers=player)
    theirs = await api.get(f"{PAYMENTS}/history", headers=other, params={"user_id": 3})
    everything = await api.get(f"{PAYMENTS}/history", headers=staff)

    assert mine.json()["total"] == everything.json()["total"] == 1
    assert theirs.json()["total"] == 0
    assert (await api.get(f"{PAYMENTS}/{payment_id}", headers=other)).status_code == 403
    assert (await api.get(booking_url, headers=other)).status_code == 403
    assert (await api.get(booking_url, headers=player)).json()["total"] == 1
