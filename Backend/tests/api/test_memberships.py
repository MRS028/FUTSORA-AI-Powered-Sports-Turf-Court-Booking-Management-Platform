import pytest

MEMBERSHIPS = "/api/v1/memberships"


@pytest.fixture
async def setup(api, admin_headers, create_user, auth_headers):
    venue = await api.post(
        "/api/v1/venues",
        headers=admin_headers,
        json={
            "name": "Demo Arena",
            "area": "Uttara",
            "address": "Road 1",
            "open_time": "06:00",
            "close_time": "23:00",
            "slot_minutes": 60,
        },
    )
    player = await create_user("member@example.com")
    body = {
        "user_id": player.id,
        "venue_id": venue.json()["id"],
        "discount_percent": "10",
        "valid_from": "2027-01-01",
        "valid_to": "2027-01-31",
    }
    return {"body": body, "player_headers": auth_headers(player)}


async def test_admin_manages_a_membership(api, admin_headers, setup):
    created = await api.post(MEMBERSHIPS, headers=admin_headers, json=setup["body"])
    assert created.status_code == 201
    url = f"{MEMBERSHIPS}/{created.json()['id']}"

    updated = await api.patch(url, headers=admin_headers, json={"discount_percent": "15"})
    assert updated.json()["discount_percent"] == "15.00"

    assert (await api.delete(url, headers=admin_headers)).status_code == 204
    assert (await api.get(url, headers=admin_headers)).status_code == 404


async def test_overlapping_membership_returns_409(api, admin_headers, setup):
    await api.post(MEMBERSHIPS, headers=admin_headers, json=setup["body"])

    response = await api.post(
        MEMBERSHIPS,
        headers=admin_headers,
        json={**setup["body"], "valid_from": "2027-01-31", "valid_to": "2027-02-28"},
    )

    assert response.status_code == 409
    assert "memberships_no_overlap" not in response.text


@pytest.mark.parametrize(
    "changes, expected",
    [
        ({"user_id": 999999}, 404),
        ({"venue_id": 999999}, 404),
        ({"discount_percent": "0"}, 422),
        ({"valid_to": "2026-12-31"}, 422),
    ],
)
async def test_invalid_membership_is_rejected(api, admin_headers, setup, changes, expected):
    response = await api.post(MEMBERSHIPS, headers=admin_headers, json={**setup["body"], **changes})

    assert response.status_code == expected


async def test_player_sees_only_own_memberships(api, admin_headers, player_headers, setup):
    await api.post(MEMBERSHIPS, headers=admin_headers, json=setup["body"])

    own = await api.get(f"{MEMBERSHIPS}/me", headers=setup["player_headers"])
    other = await api.get(f"{MEMBERSHIPS}/me", headers=player_headers)
    everything = await api.get(MEMBERSHIPS, headers=player_headers)

    assert own.json()["total"] == 1
    assert other.json()["total"] == 0
    assert everything.status_code == 403
