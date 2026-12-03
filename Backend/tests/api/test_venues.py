import pytest

VENUES = "/api/v1/venues"
ADMIN_VENUES = "/api/v1/admin/venues"

VENUE = {
    "name": "Demo Arena",
    "area": "Uttara",
    "address": "Road 1, Sector 3",
    "open_time": "06:00",
    "close_time": "23:00",
    "slot_minutes": 60,
}
POLICY = {
    "advance_percent": "30",
    "cancellation_window_hours": 24,
    "refund_percent": "80",
    "hold_minutes": 15,
}


async def create_venue(api, headers, **changes) -> dict:
    response = await api.post(VENUES, headers=headers, json={**VENUE, **changes})
    assert response.status_code == 201, response.text
    return response.json()


async def test_admin_creates_updates_and_deactivates_a_venue(api, admin_headers):
    venue = await create_venue(api, admin_headers)
    url = f"{VENUES}/{venue['id']}"

    updated = await api.patch(url, headers=admin_headers, json={"name": "New Arena"})
    assert updated.status_code == 200 and updated.json()["name"] == "New Arena"

    assert (await api.delete(url, headers=admin_headers)).status_code == 204
    assert (await api.get(url)).status_code == 404
    assert (await api.get(VENUES)).json()["total"] == 0

    # the admin list still shows it
    inactive = await api.get(ADMIN_VENUES, headers=admin_headers, params={"is_active": False})
    assert inactive.json()["total"] == 1


async def test_anyone_can_browse_search_and_filter(api, admin_headers):
    await create_venue(api, admin_headers)
    await create_venue(api, admin_headers, name="River Side Turf", area="Mirpur")

    by_name = (await api.get(VENUES, params={"search": "river"})).json()
    by_area = (await api.get(VENUES, params={"area": "uttara"})).json()
    page = (await api.get(VENUES, params={"size": 1})).json()

    assert [item["name"] for item in by_name["items"]] == ["River Side Turf"]
    assert by_area["total"] == 1
    assert page["total"] == 2 and len(page["items"]) == 1


@pytest.mark.parametrize("method", ["post", "patch", "delete"])
async def test_players_cannot_change_venues(api, admin_headers, player_headers, method):
    venue = await create_venue(api, admin_headers)
    url = VENUES if method == "post" else f"{VENUES}/{venue['id']}"
    kwargs = {} if method == "delete" else {"json": VENUE}

    response = await getattr(api, method)(url, headers=player_headers, **kwargs)

    assert response.status_code == 403


async def test_venue_can_stay_open_past_midnight(api, admin_headers):
    venue = await create_venue(api, admin_headers, open_time="16:00", close_time="02:00")

    assert venue["close_time"] == "02:00:00"


@pytest.mark.parametrize(
    "changes",
    [
        {"close_time": "06:00"},  # same as open_time
        {"close_time": "22:30"},  # does not divide into 60 minute slots
        {"slot_minutes": 5},
        {"open_time": "06:00:30"},
        {"name": "   "},
    ],
)
async def test_invalid_venue_is_rejected(api, admin_headers, changes):
    response = await api.post(VENUES, headers=admin_headers, json={**VENUE, **changes})

    assert response.status_code == 422


@pytest.mark.parametrize("body", [{}, {"name": None}, {"owner": "x"}, {"close_time": "22:15"}])
async def test_invalid_update_is_rejected(api, admin_headers, body):
    venue = await create_venue(api, admin_headers)

    response = await api.patch(f"{VENUES}/{venue['id']}", headers=admin_headers, json=body)

    assert response.status_code == 422


async def test_venue_policy_is_set_by_admin_and_visible_to_all(api, admin_headers):
    venue = await create_venue(api, admin_headers)
    url = f"{VENUES}/{venue['id']}/policy"

    assert (await api.get(url)).status_code == 404

    created = await api.put(url, headers=admin_headers, json=POLICY)
    changed = await api.put(url, headers=admin_headers, json={**POLICY, "refund_percent": "50"})

    assert created.status_code == changed.status_code == 200
    assert (await api.get(url)).json()["refund_percent"] == "50.00"


async def test_policy_percent_above_100_is_rejected(api, admin_headers):
    venue = await create_venue(api, admin_headers)

    response = await api.put(
        f"{VENUES}/{venue['id']}/policy",
        headers=admin_headers,
        json={**POLICY, "advance_percent": "101"},
    )

    assert response.status_code == 422


async def test_slots_are_90_minutes_unless_told_otherwise(api, admin_headers):
    body = {"name": "Slot Arena", "area": "Uttara", "address": "Road 1"}

    good = await api.post(
        "/api/v1/venues",
        headers=admin_headers,
        json={**body, "open_time": "06:00", "close_time": "00:00"},
    )
    uneven = await api.post(
        "/api/v1/venues",
        headers=admin_headers,
        json={**body, "open_time": "06:00", "close_time": "23:00"},
    )

    assert good.status_code == 201
    assert good.json()["slot_minutes"] == 90
    assert uneven.status_code == 422  # 17 hours is not a whole number of 90 minute slots


async def test_venue_is_open_24_hours_unless_the_admin_limits_it(api, admin_headers):
    body = {"name": "Night Arena", "area": "Uttara", "address": "Road 1"}
    created = (await api.post(VENUES, headers=admin_headers, json=body)).json()
    court = (
        await api.post(
            "/api/v1/courts",
            headers=admin_headers,
            json={
                "venue_id": created["id"],
                "name": "Court A",
                "sport_type": "futsal",
                "capacity": 12,
                "base_price": "1000",
            },
        )
    ).json()
    slots_url = f"/api/v1/courts/{court['id']}/slots"
    day = {"date": "2030-01-07"}

    all_day = await api.get(slots_url, params=day)
    limited = await api.patch(
        f"{VENUES}/{created['id']}",
        headers=admin_headers,
        json={"open_time": "06:00", "close_time": "21:00"},
    )
    shorter = await api.get(slots_url, params=day)
    back = await api.patch(
        f"{VENUES}/{created['id']}",
        headers=admin_headers,
        json={"open_time": "00:00", "close_time": "00:00"},
    )
    odd = await api.patch(
        f"{VENUES}/{created['id']}",
        headers=admin_headers,
        json={"open_time": "06:00", "close_time": "06:00"},
    )

    assert created["open_24_hours"] is True
    assert len(all_day.json()) == 16  # 24 hours in 90 minute slots
    assert limited.json()["open_24_hours"] is False
    assert len(shorter.json()) == 10
    assert back.json()["open_24_hours"] is True
    assert odd.status_code == 422  # business rule errors answer 422


async def test_venue_info_can_be_set_shown_and_cleared(api, admin_headers):
    info = {
        "description": "Turf with floodlights",
        "phone": "01711-223344",
        "facilities": ["Parking", "Floodlights"],
        "terms": "1. Be on time.\n2. No metal studs.",
    }
    venue = await create_venue(api, admin_headers, **info)

    shown = await api.get(f"{VENUES}/{venue['id']}")
    cleared = await api.patch(
        f"{VENUES}/{venue['id']}",
        headers=admin_headers,
        json={"terms": "", "phone": "", "facilities": []},
    )
    bad_phone = await api.patch(
        f"{VENUES}/{venue['id']}", headers=admin_headers, json={"phone": "call me"}
    )

    assert {key: shown.json()[key] for key in info} == info
    assert cleared.json()["terms"] is None
    assert cleared.json()["phone"] is None
    assert cleared.json()["facilities"] == []
    assert cleared.json()["description"] == "Turf with floodlights"  # not touched
    assert bad_phone.status_code == 422


async def test_other_slot_lengths_are_refused(api, admin_headers):
    body = {"name": "Odd Arena", "area": "Uttara", "address": "Road 1", "open_time": "06:00"}

    created = await api.post(VENUES, headers=admin_headers, json={**body, "slot_minutes": 45})
    venue = (
        await api.post(VENUES, headers=admin_headers, json={**body, "close_time": "00:00"})
    ).json()
    changed = await api.patch(
        f"{VENUES}/{venue['id']}", headers=admin_headers, json={"slot_minutes": 45}
    )

    assert created.status_code == 422
    assert changed.status_code == 422
