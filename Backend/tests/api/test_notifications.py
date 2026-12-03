# ruff: noqa: F811
from tests.api.test_payments import shop  # noqa: F401

URL = "/api/v1/notifications"


async def titles(api, headers, **params):
    response = await api.get(URL, headers=headers, params=params)
    assert response.status_code == 200
    return [item["title"] for item in response.json()["items"]]


async def test_new_booking_tells_the_player_and_the_staff(api, shop):
    headers = shop["headers"]

    assert "Slot held for you" in await titles(api, headers["player"])
    assert "New booking" in await titles(api, headers["admin"])
    assert "New booking" in await titles(api, headers["staff"])
    # another player gets nothing about it
    assert await titles(api, headers["other"]) == []


async def test_confirming_and_cancelling_send_the_right_messages(api, shop):
    headers = shop["headers"]
    base = f"/api/v1/bookings/{shop['booking_id']}"

    await api.patch(f"{base}/status", headers=headers["staff"], json={"status": "confirmed"})
    assert "Booking confirmed" in await titles(api, headers["player"])

    await api.post(f"{base}/cancel", headers=headers["player"])
    assert "Booking cancelled" in await titles(api, headers["player"])
    assert "Customer cancelled a booking" in await titles(api, headers["admin"])


async def test_unread_count_read_one_and_read_all(api, shop):
    player = shop["headers"]["player"]
    before = (await api.get(f"{URL}/unread-count", headers=player)).json()["unread"]
    assert before >= 1

    first = (await api.get(URL, headers=player)).json()["items"][0]
    read = await api.post(f"{URL}/{first['id']}/read", headers=player)
    assert read.status_code == 200 and read.json()["read_at"] is not None
    assert (await api.get(f"{URL}/unread-count", headers=player)).json()["unread"] == before - 1

    assert (await api.post(f"{URL}/read-all", headers=player)).status_code == 204
    assert (await api.get(f"{URL}/unread-count", headers=player)).json()["unread"] == 0
    assert await titles(api, player, unread_only=True) == []
    assert len(await titles(api, player)) >= 1  # read ones stay in the list


async def test_nobody_can_read_someone_elses_notification(api, shop):
    headers = shop["headers"]
    mine = (await api.get(URL, headers=headers["player"])).json()["items"][0]

    stolen = await api.post(f"{URL}/{mine['id']}/read", headers=headers["other"])
    unread = (await api.get(f"{URL}/unread-count", headers=headers["player"])).json()["unread"]

    assert stolen.status_code == 404
    assert unread >= 1  # still unread


async def test_login_is_needed(api):
    assert (await api.get(URL)).status_code == 401
    assert (await api.get(f"{URL}/unread-count")).status_code == 401
