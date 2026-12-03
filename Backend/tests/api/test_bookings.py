import asyncio
import hashlib
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import update

from app.core.config import get_settings
from app.modules.bookings.models import Booking
from app.modules.bookings.repositories.booking_repository import BookingRepository
from app.modules.users.models import UserRole

BOOKINGS = "/api/v1/bookings"
QUOTE = "/api/v1/bookings/quote"
FRIDAY = 4
MONDAY = 0


def upcoming(weekday: int) -> date:
    """The given weekday, at least one week from today."""
    start = date.today() + timedelta(days=7)
    return start + timedelta(days=(weekday - start.weekday()) % 7)


def slot_time(day: date, hour: int) -> str:
    return f"{day.isoformat()}T{hour:02d}:00:00+06:00"


@pytest.fixture
async def shop(api, create_user, auth_headers):
    """A venue with a policy, one court with price rules, and users of every role."""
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
    venue_id = venue.json()["id"]
    court = await api.post(
        "/api/v1/courts",
        headers=admin,
        json={
            "venue_id": venue_id,
            "name": "Court A",
            "sport_type": "futsal",
            "capacity": 12,
            "base_price": "1000",
        },
    )
    court_id = court.json()["id"]
    await api.post(
        f"/api/v1/courts/{court_id}/price-rules",
        headers=admin,
        json={"day_type": "weekend", "start_time": "18:00", "end_time": "23:00", "price": "1500"},
    )

    async def set_policy(window_hours: int = 24) -> None:
        response = await api.put(
            f"/api/v1/venues/{venue_id}/policy",
            headers=admin,
            json={
                "advance_percent": "30",
                "cancellation_window_hours": window_hours,
                "refund_percent": "80",
                "hold_minutes": 15,
            },
        )
        assert response.status_code == 200

    await set_policy()
    return {
        "users": users,
        "headers": headers,
        "venue_id": venue_id,
        "court_id": court_id,
        "set_policy": set_policy,
    }


def body(shop, day: date, start: int = 10, end: int = 11, **extra) -> dict:
    return {
        "court_id": shop["court_id"],
        "start_at": slot_time(day, start),
        "end_at": slot_time(day, end),
        **extra,
    }


async def book(api, shop, who: str = "player", day: date | None = None, **kwargs):
    day = day or upcoming(MONDAY)
    return await api.post(BOOKINGS, headers=shop["headers"][who], json=body(shop, day, **kwargs))


# ---- price and availability ----


async def test_quote_uses_weekend_rule_and_membership_discount(api, shop):
    friday = upcoming(FRIDAY)
    await api.post(
        "/api/v1/memberships",
        headers=shop["headers"]["admin"],
        json={
            "user_id": shop["users"]["player"].id,
            "venue_id": shop["venue_id"],
            "discount_percent": "10",
            "valid_from": date.today().isoformat(),
            "valid_to": (date.today() + timedelta(days=60)).isoformat(),
        },
    )
    request = body(shop, friday, 17, 19)  # one off-peak slot and one peak slot

    member = (await api.post(QUOTE, headers=shop["headers"]["player"], json=request)).json()
    guest = (await api.post(QUOTE, headers=shop["headers"]["other"], json=request)).json()

    assert [slot["price"] for slot in member["slots"]] == ["1000.00", "1500.00"]
    assert member["subtotal"] == "2500.00"
    assert member["discount_amount"] == "250.00"
    assert member["total_price"] == "2250.00"
    assert member["advance_amount"] == "675.00"
    assert guest["total_price"] == "2500.00"


ADJUSTMENTS = "/api/v1/price-adjustments"


async def add_adjustment(api, shop, **fields):
    day = upcoming(FRIDAY)
    data = {
        "venue_id": shop["venue_id"],
        "name": "Eid special",
        "kind": "increase",
        "percent": "20",
        "valid_from": day.isoformat(),
        "valid_to": day.isoformat(),
        **fields,
    }
    return await api.post(ADJUSTMENTS, headers=shop["headers"]["admin"], json=data)


async def test_price_increase_and_discount_change_the_slot_prices(api, shop):
    friday, monday = upcoming(FRIDAY), upcoming(MONDAY)
    increase = await add_adjustment(api, shop)
    discount = await add_adjustment(
        api, shop, name="Monday offer", kind="discount", percent="10",
        valid_from=monday.isoformat(), valid_to=monday.isoformat(),
    )  # fmt: skip
    player = shop["headers"]["player"]

    on_friday = (await api.post(QUOTE, headers=player, json=body(shop, friday, 17, 19))).json()
    on_monday = (await api.post(QUOTE, headers=player, json=body(shop, monday, 10, 11))).json()
    slots = await api.get(
        f"/api/v1/courts/{shop['court_id']}/slots", params={"date": friday.isoformat()}
    )

    assert increase.status_code == discount.status_code == 201
    assert [slot["price"] for slot in on_friday["slots"]] == ["1200.00", "1800.00"]
    assert on_friday["price_notes"] == ["Eid special (+20%)"]
    assert on_monday["total_price"] == "900.00"
    assert on_monday["price_notes"] == ["Monday offer (-10%)"]
    assert slots.json()[0]["price"] == "1200.00"  # the slot list shows the new price too


async def test_adjustment_is_limited_to_its_court_dates_and_active_flag(api, shop):
    friday = upcoming(FRIDAY)
    admin, player = shop["headers"]["admin"], shop["headers"]["player"]
    other_court = (
        await api.post(
            "/api/v1/courts",
            headers=admin,
            json={
                "venue_id": shop["venue_id"],
                "name": "Court B",
                "sport_type": "futsal",
                "capacity": 12,
                "base_price": "1000",
            },
        )
    ).json()["id"]
    created = (await add_adjustment(api, shop, court_id=other_court, kind="discount")).json()
    request = body(shop, friday, 10, 11)

    first = (await api.post(QUOTE, headers=player, json=request)).json()  # court A: untouched
    request["court_id"] = other_court
    cheaper = (await api.post(QUOTE, headers=player, json=request)).json()
    await api.patch(f"{ADJUSTMENTS}/{created['id']}", headers=admin, json={"is_active": False})
    switched_off = (await api.post(QUOTE, headers=player, json=request)).json()

    assert first["total_price"] == "1000.00"
    assert cheaper["total_price"] == "800.00"
    assert switched_off["total_price"] == "1000.00"


async def test_membership_discount_is_taken_after_the_adjustment(api, shop):
    friday = upcoming(FRIDAY)
    await add_adjustment(api, shop, kind="increase", percent="50")
    await api.post(
        "/api/v1/memberships",
        headers=shop["headers"]["admin"],
        json={
            "user_id": shop["users"]["player"].id,
            "venue_id": shop["venue_id"],
            "discount_percent": "10",
            "valid_from": date.today().isoformat(),
            "valid_to": (date.today() + timedelta(days=60)).isoformat(),
        },
    )

    quote = (
        await api.post(QUOTE, headers=shop["headers"]["player"], json=body(shop, friday, 10, 11))
    ).json()

    assert quote["subtotal"] == "1500.00"
    assert quote["total_price"] == "1350.00"


async def test_adjustment_input_is_checked_and_only_admins_may_manage_it(api, shop):
    day = upcoming(FRIDAY).isoformat()
    too_big = await add_adjustment(api, shop, kind="discount", percent="150")
    backwards = await add_adjustment(api, shop, valid_from=day, valid_to="2000-01-01")
    wrong_court = await add_adjustment(api, shop, court_id=999999)
    by_staff = await api.post(
        ADJUSTMENTS, headers=shop["headers"]["staff"], json={"venue_id": shop["venue_id"]}
    )
    listed = await api.get(
        ADJUSTMENTS, headers=shop["headers"]["admin"], params={"venue_id": shop["venue_id"]}
    )

    assert too_big.status_code == 422
    assert backwards.status_code == 422
    assert wrong_court.status_code == 404
    assert by_staff.status_code == 403
    assert listed.json()["total"] == 0


async def test_booked_slot_is_shown_as_unavailable(api, shop):
    day = upcoming(MONDAY)
    url = f"/api/v1/courts/{shop['court_id']}/slots"
    assert (await book(api, shop, day=day)).status_code == 201

    slots = (await api.get(url, params={"date": day.isoformat()})).json()
    taken = [slot["start_at"] for slot in slots if not slot["is_available"]]
    past = (await api.get(url, params={"date": "2020-01-01"})).json()

    assert len(slots) == 17
    assert taken == [slot_time(day, 10)]
    assert not any(slot["is_available"] for slot in past)


# ---- creating ----


async def test_player_booking_is_pending_with_a_hold(api, shop):
    response = await book(api, shop)

    booking = response.json()
    assert response.status_code == 201
    assert booking["status"] == "pending"
    assert booking["total_price"] == "1000.00"
    assert booking["advance_paid"] == "0.00"
    assert booking["hold_expires_at"] is not None
    assert booking["user_id"] == shop["users"]["player"].id


async def test_overlapping_booking_returns_409(api, shop):
    await book(api, shop, start=10, end=12)

    response = await book(api, shop, who="other", start=11, end=13)
    next_slot = await book(api, shop, who="other", start=12, end=13)

    assert response.status_code == 409
    assert next_slot.status_code == 201


async def test_concurrent_requests_cannot_double_book(api, shop, monkeypatch):
    # this test is about double booking, so the cap of unpaid bookings must not get in the way
    monkeypatch.setattr(get_settings(), "max_pending_bookings", 100)
    for hour in range(8, 14):
        results = await asyncio.gather(
            book(api, shop, who="player", start=hour, end=hour + 1),
            book(api, shop, who="other", start=hour, end=hour + 1),
        )

        assert sorted(result.status_code for result in results) == [201, 409]


async def test_database_constraint_alone_also_returns_409(api, shop, monkeypatch):
    await book(api, shop)

    async def sees_nothing(self, court_id, start_at, end_at):
        return []

    # switch off the friendly check, as if two requests passed it at the same moment
    monkeypatch.setattr(BookingRepository, "find_taken", sees_nothing)
    response = await book(api, shop, who="other")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"
    assert "bookings_no_overlap" not in response.text


async def test_expired_hold_frees_the_slot(api, shop, session_factory):
    first = (await book(api, shop)).json()
    async with session_factory() as session:
        past = datetime.now(UTC) - timedelta(minutes=1)
        await session.execute(update(Booking).values(hold_expires_at=past))
        await session.commit()

    second = await book(api, shop, who="other")
    old = await api.get(f"{BOOKINGS}/{first['id']}", headers=shop["headers"]["player"])

    assert second.status_code == 201
    assert old.json()["status"] == "cancelled"
    assert old.json()["cancelled_by"] == "expired"


@pytest.mark.parametrize(
    "changes, expected",
    [
        ({"start_at": "2020-01-06T10:00:00+06:00", "end_at": "2020-01-06T11:00:00+06:00"}, 422),
        ({"start_at": "2027-03-01T10:30:00+06:00", "end_at": "2027-03-01T11:30:00+06:00"}, 422),
        ({"start_at": "2027-03-01T10:00:00", "end_at": "2027-03-01T11:00:00"}, 422),
        ({"court_id": 999999}, 404),
        ({"total_price": "1"}, 422),  # the client cannot choose the price
        ({"status": "confirmed"}, 422),
    ],
)
async def test_invalid_booking_is_rejected(api, shop, changes, expected):
    request = {**body(shop, upcoming(MONDAY)), **changes}

    response = await api.post(BOOKINGS, headers=shop["headers"]["player"], json=request)

    assert response.status_code == expected


async def test_venue_without_policy_cannot_be_booked(api, shop):
    admin = shop["headers"]["admin"]
    venue = await api.post(
        "/api/v1/venues",
        headers=admin,
        json={
            "name": "New Venue",
            "area": "Mirpur",
            "address": "Road 2",
            "open_time": "06:00",
            "close_time": "23:00",
            "slot_minutes": 60,
        },
    )
    court = await api.post(
        "/api/v1/courts",
        headers=admin,
        json={
            "venue_id": venue.json()["id"],
            "name": "Court B",
            "sport_type": "futsal",
            "capacity": 10,
            "base_price": "500",
        },
    )

    response = await api.post(
        BOOKINGS,
        headers=shop["headers"]["player"],
        json={**body(shop, upcoming(MONDAY)), "court_id": court.json()["id"]},
    )

    assert response.status_code == 422


async def test_only_staff_can_book_for_someone_else(api, shop):
    other_id = shop["users"]["other"].id

    by_player = await book(api, shop, user_id=other_id)
    by_staff = await book(api, shop, who="staff", user_id=other_id)
    missing = await book(api, shop, who="staff", start=15, end=16, user_id=999999)

    assert by_player.status_code == 403
    assert by_staff.status_code == 201
    assert by_staff.json()["user_id"] == other_id
    assert by_staff.json()["created_by"] == shop["users"]["staff"].id
    assert by_staff.json()["hold_expires_at"] is None
    assert missing.status_code == 404


async def test_staff_can_search_customers_but_players_cannot(api, shop):
    url = "/api/v1/customers"

    found = await api.get(url, headers=shop["headers"]["staff"], params={"search": "other@"})
    forbidden = await api.get(url, headers=shop["headers"]["player"])

    assert [item["email"] for item in found.json()["items"]] == ["other@example.com"]
    assert forbidden.status_code == 403


async def test_staff_can_look_up_names_by_id(api, shop):
    ids = [shop["users"]["player"].id, shop["users"]["staff"].id]

    url = "/api/v1/customers"
    found = await api.get(url, headers=shop["headers"]["staff"], params={"ids": ids})
    forbidden = await api.get(url, headers=shop["headers"]["player"], params={"ids": ids})

    assert sorted(item["id"] for item in found.json()["items"]) == sorted(ids)
    assert forbidden.status_code == 403


# ---- reading ----


async def test_players_see_only_their_own_bookings(api, shop):
    mine = (await book(api, shop)).json()
    await book(api, shop, who="other", start=12, end=13)
    player, other, staff = (shop["headers"][name] for name in ("player", "other", "staff"))

    history = await api.get(BOOKINGS, headers=player)
    spoofed = await api.get(BOOKINGS, headers=player, params={"user_id": shop["users"]["other"].id})
    everything = await api.get(BOOKINGS, headers=staff, params={"venue_id": shop["venue_id"]})
    stolen = await api.get(f"{BOOKINGS}/{mine['id']}", headers=other)

    assert [item["id"] for item in history.json()["items"]] == [mine["id"]]
    assert [item["id"] for item in spoofed.json()["items"]] == [mine["id"]]
    assert everything.json()["total"] == 2
    assert stolen.status_code == 403
    assert (await api.get(BOOKINGS)).status_code == 401


# ---- cancelling and status ----


async def test_cancel_frees_the_slot_and_cannot_be_repeated(api, shop):
    booking = (await book(api, shop)).json()
    url = f"{BOOKINGS}/{booking['id']}/cancel"

    stolen = await api.post(url, headers=shop["headers"]["other"])
    cancelled = await api.post(url, headers=shop["headers"]["player"])
    again = await api.post(url, headers=shop["headers"]["player"])
    rebooked = await book(api, shop, who="other")

    assert stolen.status_code == 403
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["cancelled_at"] is not None
    assert cancelled.json()["cancelled_by"] == "customer"
    assert again.status_code == 409
    assert rebooked.status_code == 201


async def test_confirmed_booking_follows_the_cancellation_window(api, shop):
    await shop["set_policy"](window_hours=720)  # 30 days, the booking is closer than that
    booking = (await book(api, shop)).json()
    url = f"{BOOKINGS}/{booking['id']}"
    await api.patch(f"{url}/status", headers=shop["headers"]["staff"], json={"status": "confirmed"})

    by_player = await api.post(f"{url}/cancel", headers=shop["headers"]["player"])
    by_admin = await api.post(f"{url}/cancel", headers=shop["headers"]["admin"])

    assert by_player.status_code == 422
    assert by_admin.status_code == 200
    assert by_admin.json()["cancelled_by"] == "staff"


async def test_status_changes_follow_the_state_machine(api, shop):
    booking = (await book(api, shop)).json()
    url = f"{BOOKINGS}/{booking['id']}/status"
    staff = shop["headers"]["staff"]

    async def change(status: str, headers=staff) -> int:
        return (await api.patch(url, headers=headers, json={"status": status})).status_code

    assert await change("confirmed", shop["headers"]["player"]) == 403
    assert await change("completed") == 409  # pending cannot jump to completed
    assert await change("cancelled") == 422  # has its own endpoint
    assert await change("confirmed") == 200
    assert await change("pending") == 409
    assert await change("completed") == 422  # the booking has not ended yet


async def test_finished_booking_can_be_completed_but_never_reopened(api, shop, session_factory):
    player = shop["users"]["player"]
    start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) - timedelta(days=1)
    async with session_factory() as session:
        booking = Booking(
            court_id=shop["court_id"],
            user_id=player.id,
            created_by=player.id,
            start_at=start,
            end_at=start + timedelta(hours=1),
            status="confirmed",
            total_price=Decimal("1000"),
        )
        session.add(booking)
        await session.commit()
        booking_id = booking.id

    url = f"{BOOKINGS}/{booking_id}/status"
    staff = shop["headers"]["staff"]
    completed = await api.patch(url, headers=staff, json={"status": "completed"})
    reopened = await api.patch(url, headers=staff, json={"status": "pending"})

    assert completed.json()["status"] == "completed"
    assert reopened.status_code == 409


# ---- the customer must accept the venue terms ----


async def add_terms(api, shop) -> None:
    await api.patch(
        f"/api/v1/venues/{shop['venue_id']}",
        headers=shop["headers"]["admin"],
        json={"terms": "No refund for late arrivals."},
    )


async def test_player_must_accept_the_venue_terms(api, shop):
    await add_terms(api, shop)

    without = await book(api, shop)
    refused = await book(api, shop, accepted_terms=False)
    accepted = await book(api, shop, accepted_terms=True)

    assert without.status_code == 422 and refused.status_code == 422
    assert "terms" in without.json()["error"]["message"]
    assert accepted.status_code == 201
    assert accepted.json()["terms_accepted_at"] is not None


async def test_the_accepted_text_is_remembered_as_a_hash(api, shop, session_factory):
    await add_terms(api, shop)
    made = (await book(api, shop, accepted_terms=True)).json()

    async with session_factory() as session:
        booking = await session.get(Booking, made["id"])
    assert booking.terms_hash == hashlib.sha256(b"No refund for late arrivals.").hexdigest()


async def test_walk_in_booking_by_staff_needs_no_checkbox(api, shop):
    await add_terms(api, shop)
    other_id = shop["users"]["other"].id

    walk_in = await book(api, shop, who="staff", user_id=other_id)

    assert walk_in.status_code == 201
    assert walk_in.json()["terms_accepted_at"] is None


async def test_venue_without_terms_asks_for_nothing(api, shop):
    made = await book(api, shop)

    assert made.status_code == 201
    assert made.json()["terms_accepted_at"] is None
