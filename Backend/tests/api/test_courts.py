import pytest

VENUES = "/api/v1/venues"
COURTS = "/api/v1/courts"
RULES = "/api/v1/price-rules"


@pytest.fixture
async def venue(api, admin_headers) -> dict:
    body = {
        "name": "Demo Arena",
        "area": "Uttara",
        "address": "Road 1, Sector 3",
        "open_time": "06:00",
        "close_time": "23:00",
        "slot_minutes": 60,
    }
    return (await api.post(VENUES, headers=admin_headers, json=body)).json()


@pytest.fixture
def make_court(api, admin_headers, venue):
    async def make(name: str = "Court A", sport: str = "futsal", price: str = "1500") -> dict:
        body = {
            "venue_id": venue["id"],
            "name": name,
            "sport_type": sport,
            "capacity": 12,
            "base_price": price,
        }
        response = await api.post(COURTS, headers=admin_headers, json=body)
        assert response.status_code == 201, response.text
        return response.json()

    return make


def rule(**changes) -> dict:
    return {
        "day_type": "weekday",
        "start_time": "18:00",
        "end_time": "22:00",
        "price": "2000",
        **changes,
    }


async def test_filter_and_search_courts(api, make_court):
    await make_court("Futsal One", "futsal", "1500")
    await make_court("Badminton One", "badminton", "500")
    await make_court("Cricket Net", "cricket", "2500")

    async def names(**params) -> list[str]:
        response = await api.get(COURTS, params=params)
        assert response.status_code == 200, response.text
        return [court["name"] for court in response.json()["items"]]

    assert await names(sport_type="badminton") == ["Badminton One"]
    assert await names(min_price=1000, max_price=2000) == ["Futsal One"]
    assert await names(search="net") == ["Cricket Net"]
    assert await names(venue_id=999) == []
    assert len(await names(size=2)) == 2


async def test_duplicate_court_name_returns_409(api, admin_headers, venue, make_court):
    court = await make_court()

    response = await api.post(
        COURTS,
        headers=admin_headers,
        json={
            "venue_id": venue["id"],
            "name": court["name"],
            "sport_type": "futsal",
            "capacity": 10,
            "base_price": "1000",
        },
    )

    assert response.status_code == 409


async def test_court_needs_an_existing_active_venue(api, admin_headers, venue):
    body = {"name": "X1", "sport_type": "futsal", "capacity": 10, "base_price": "100"}

    missing = await api.post(COURTS, headers=admin_headers, json={**body, "venue_id": 999})
    await api.delete(f"{VENUES}/{venue['id']}", headers=admin_headers)
    inactive = await api.post(COURTS, headers=admin_headers, json={**body, "venue_id": venue["id"]})

    assert missing.status_code == 404
    assert inactive.status_code == 422


async def test_courts_of_an_inactive_venue_are_hidden(api, admin_headers, venue, make_court):
    court = await make_court()

    await api.delete(f"{VENUES}/{venue['id']}", headers=admin_headers)

    assert (await api.get(COURTS)).json()["total"] == 0
    assert (await api.get(f"{COURTS}/{court['id']}")).status_code == 404
    admin_list = await api.get("/api/v1/admin/courts", headers=admin_headers)
    assert admin_list.json()["total"] == 1


async def test_update_and_deactivate_court(api, admin_headers, make_court):
    url = f"{COURTS}/{(await make_court())['id']}"

    updated = await api.patch(url, headers=admin_headers, json={"base_price": "1800.50"})
    assert updated.json()["base_price"] == "1800.50"

    assert (await api.delete(url, headers=admin_headers)).status_code == 204
    assert (await api.get(url)).status_code == 404


async def test_player_cannot_manage_courts_or_prices(api, player_headers, make_court):
    court = await make_court()

    update = await api.patch(
        f"{COURTS}/{court['id']}", headers=player_headers, json={"base_price": "1"}
    )
    add_rule = await api.post(
        f"{COURTS}/{court['id']}/price-rules", headers=player_headers, json=rule()
    )

    assert update.status_code == add_rule.status_code == 403


async def test_price_rules_can_be_added_changed_and_removed(api, admin_headers, make_court):
    url = f"{COURTS}/{(await make_court())['id']}/price-rules"

    created = await api.post(url, headers=admin_headers, json=rule())
    assert created.status_code == 201
    rule_url = f"{RULES}/{created.json()['id']}"

    updated = await api.patch(rule_url, headers=admin_headers, json={"price": "2200"})
    assert updated.json()["price"] == "2200.00"
    assert len((await api.get(url)).json()) == 1

    assert (await api.delete(rule_url, headers=admin_headers)).status_code == 204
    assert (await api.get(url)).json() == []


@pytest.mark.parametrize(
    "second, expected",
    [
        ({"start_time": "21:00", "end_time": "23:00"}, 409),  # overlaps
        ({"start_time": "17:00", "end_time": "00:00"}, 409),  # covers it until midnight
        ({"start_time": "22:00", "end_time": "00:00"}, 201),  # starts when the first ends
        ({"day_type": "weekend"}, 201),  # another day type
    ],
)
async def test_price_rules_cannot_overlap(api, admin_headers, make_court, second, expected):
    url = f"{COURTS}/{(await make_court())['id']}/price-rules"
    await api.post(url, headers=admin_headers, json=rule())

    response = await api.post(url, headers=admin_headers, json=rule(**second))

    assert response.status_code == expected


async def test_invalid_price_rules_are_rejected(api, admin_headers, make_court):
    url = f"{COURTS}/{(await make_court())['id']}/price-rules"
    created = await api.post(url, headers=admin_headers, json=rule())

    backwards = await api.post(
        url, headers=admin_headers, json=rule(start_time="10:00", end_time="09:00")
    )
    free = await api.post(url, headers=admin_headers, json=rule(price="0"))
    bad_update = await api.patch(
        f"{RULES}/{created.json()['id']}", headers=admin_headers, json={"end_time": "17:00"}
    )

    assert backwards.status_code == free.status_code == bad_update.status_code == 422
