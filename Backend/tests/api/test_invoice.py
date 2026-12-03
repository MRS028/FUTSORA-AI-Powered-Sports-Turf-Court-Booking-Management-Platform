# ruff: noqa: F811
from decimal import Decimal

from tests.api.test_payments import shop  # noqa: F401


async def test_owner_sees_the_invoice(api, shop):
    booking_id = shop["booking_id"]
    response = await api.get(
        f"/api/v1/bookings/{booking_id}/invoice", headers=shop["headers"]["player"]
    )

    assert response.status_code == 200
    data = response.json()
    assert data["invoice_number"] == f"INV-{booking_id:06d}"
    assert data["booking_id"] == booking_id
    assert data["customer"]["email"] == "player@example.com"
    assert data["venue"]["name"] == "Demo Arena"
    assert data["court"] == "Court A"
    assert Decimal(data["balance_due"]) <= Decimal(data["total_price"])


async def test_staff_can_see_it_too(api, shop):
    url = f"/api/v1/bookings/{shop['booking_id']}/invoice"
    assert (await api.get(url, headers=shop["headers"]["staff"])).status_code == 200


async def test_other_players_cannot_see_it(api, shop):
    url = f"/api/v1/bookings/{shop['booking_id']}/invoice"
    assert (await api.get(url, headers=shop["headers"]["other"])).status_code in (403, 404)


async def test_login_is_needed_and_unknown_booking_is_404(api, shop):
    assert (await api.get("/api/v1/bookings/1/invoice")).status_code == 401
    missing = await api.get("/api/v1/bookings/999999/invoice", headers=shop["headers"]["player"])
    assert missing.status_code == 404
