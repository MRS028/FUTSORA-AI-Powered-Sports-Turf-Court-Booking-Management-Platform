"""Reports are checked against a small data set whose totals are easy to count by hand."""

from datetime import datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from app.modules.bookings.models import Booking
from app.modules.courts.models import Court
from app.modules.payments.models import Payment, Refund
from app.modules.users.models import UserRole
from app.modules.venues.models import Venue

DASHBOARD = "/api/v1/admin/dashboard"
DHAKA = ZoneInfo("Asia/Dhaka")
RANGE = {"date_from": "2027-01-04", "date_to": "2027-01-05"}


def local(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2027, 1, day, hour, minute, tzinfo=DHAKA)


@pytest.fixture
async def data(create_user, session_factory, auth_headers):
    """Two courts open 10 hours a day, and three bookings on 4 and 5 January 2027."""
    admin = await create_user("admin@example.com", role=UserRole.ADMIN)
    staff = await create_user("staff@example.com", role=UserRole.STAFF)
    player = await create_user("player@example.com")

    async with session_factory() as session:
        venue = Venue(
            name="Demo Arena",
            area="Uttara",
            address="Road 1",
            open_time=time(8),
            close_time=time(18),
            slot_minutes=60,
        )
        session.add(venue)
        await session.flush()
        courts = [
            Court(
                venue_id=venue.id,
                name=name,
                sport_type="futsal",
                capacity=10,
                base_price=Decimal("1000"),
            )
            for name in ("Court A", "Court B")
        ]
        session.add_all(courts)
        await session.flush()

        def booking(court: int, day: int, start: int, end: int, status: str) -> Booking:
            return Booking(
                court_id=courts[court].id,
                user_id=player.id,
                created_by=player.id,
                start_at=local(day, start),
                end_at=local(day, end),
                status=status,
                total_price=Decimal("2000"),
            )

        bookings = [
            booking(0, 4, 10, 12, "completed"),  # 2 hours
            booking(0, 5, 10, 13, "confirmed"),  # 3 hours
            booking(1, 5, 10, 11, "cancelled"),  # does not count as use
        ]
        session.add_all(bookings)
        await session.flush()

        def payment(index: int, amount: str, status: str, paid_at: datetime | None) -> Payment:
            return Payment(
                booking_id=bookings[index].id,
                user_id=player.id,
                amount=Decimal(amount),
                payment_type="advance",
                gateway="offline",
                method="cash",
                transaction_id=f"OF-{index}-{amount}",
                status=status,
                paid_at=paid_at,
            )

        payments = [
            payment(0, "2000", "paid", local(4, 12)),
            # 00:30 in Dhaka is still the previous day in UTC; it must count on the 5th
            payment(1, "500", "paid", local(5, 0, 30)),
            payment(2, "300", "partially_refunded", local(5, 9)),
            payment(1, "999", "failed", None),
        ]
        session.add_all(payments)
        await session.flush()
        session.add(
            Refund(
                payment_id=payments[2].id,
                amount=Decimal("100"),
                refund_transaction_id="RF-1",
                status="refunded",
                reason="demo",
                requested_by=admin.id,
                updated_at=local(5, 15),
            )
        )
        await session.commit()

    return {
        "admin": auth_headers(admin),
        "staff": auth_headers(staff),
        "player": auth_headers(player),
        "courts": [court.id for court in courts],
    }


async def get(api, data, path: str, who: str = "admin", **params):
    return await api.get(path, headers=data[who], params=params)


async def test_revenue_by_date_and_court(api, data):
    report = (await get(api, data, f"{DASHBOARD}/revenue", **RANGE)).json()

    assert report["total"] == {"gross": "2800.00", "refunds": "100.00", "net": "2700.00"}
    assert [(day["date"], day["net"]) for day in report["by_date"]] == [
        ("2027-01-04", "2000.00"),
        ("2027-01-05", "700.00"),
    ]
    assert [court["net"] for court in report["by_court"]] == ["2500.00", "200.00"]


async def test_occupancy_counts_used_hours_only(api, data):
    report = (await get(api, data, f"{DASHBOARD}/occupancy", **RANGE)).json()

    first, second = report["courts"]
    assert (first["booked_hours"], first["available_hours"]) == ("5.00", "20.00")
    assert first["utilization_percent"] == "25.00"
    assert second["utilization_percent"] == "0.00"
    assert report["utilization_percent"] == "12.50"


async def test_booking_and_payment_statistics(api, data):
    bookings = (await get(api, data, f"{DASHBOARD}/bookings", **RANGE)).json()
    courts = (await get(api, data, f"{DASHBOARD}/courts", **RANGE)).json()

    assert bookings["total"] == 3
    assert bookings["by_status"] == {"cancelled": 1, "completed": 1, "confirmed": 1}
    assert [day["bookings"] for day in bookings["by_date"]] == [1, 1]
    assert (courts[0]["bookings"], courts[0]["net_revenue"]) == (2, "2500.00")


async def test_overview_and_recent_activities(api, data):
    overview = (await get(api, data, f"{DASHBOARD}/overview")).json()
    recent = (await get(api, data, f"{DASHBOARD}/recent-activities", limit=2)).json()
    statistics = (
        await get(
            api,
            data,
            f"{DASHBOARD}/payment-statistics",
            date_from="2026-01-01",
            date_to="2026-12-31",
        )
    ).json()

    assert overview["total_venues"] == 1
    assert overview["active_courts"] == 2
    assert overview["total_users"] == 3
    assert overview["total_bookings"] == 3
    assert overview["successful_payments"] == 3
    assert overview["failed_payments"] == 1
    assert overview["refunded_amount"] == "100.00"
    assert len(recent["bookings"]) == len(recent["payments"]) == 2
    assert recent["bookings"][0]["customer_name"] == "Test User"
    assert {item["group"] for item in statistics["by_status"]} <= {
        "paid",
        "failed",
        "partially_refunded",
    }


async def test_daily_report_for_staff(api, data):
    report = await get(api, data, "/api/v1/reports/daily", who="staff", date="2027-01-05")

    assert report.status_code == 200
    body = report.json()
    assert body["revenue"]["net"] == "700.00"
    assert body["bookings_by_status"] == {"cancelled": 1, "confirmed": 1}
    assert body["payments_by_method"] == [{"group": "cash", "count": 2, "amount": "800.00"}]


async def test_admin_record_lists(api, data):
    bookings = (await get(api, data, "/api/v1/admin/bookings", status="confirmed")).json()
    payments = (await get(api, data, "/api/v1/admin/payments", status="failed")).json()

    assert bookings["total"] == 1
    assert payments["total"] == 1


@pytest.mark.parametrize(
    "path",
    [
        f"{DASHBOARD}/overview",
        f"{DASHBOARD}/revenue",
        f"{DASHBOARD}/bookings",
        f"{DASHBOARD}/courts",
        f"{DASHBOARD}/occupancy",
        f"{DASHBOARD}/payment-statistics",
        f"{DASHBOARD}/recent-activities",
        "/api/v1/admin/bookings",
        "/api/v1/admin/payments",
    ],
)
async def test_dashboard_is_admin_only(api, data, path):
    assert (await get(api, data, path, who="staff")).status_code == 403
    assert (await get(api, data, path, who="player")).status_code == 403
    assert (await api.get(path)).status_code == 401


async def test_player_cannot_see_the_daily_report(api, data):
    response = await get(api, data, "/api/v1/reports/daily", who="player")

    assert response.status_code == 403


@pytest.mark.parametrize(
    "params",
    [
        {"date_from": "2027-02-01", "date_to": "2027-01-01"},
        {"date_from": "2025-01-01", "date_to": "2027-01-01"},
        {"date_from": "not-a-date"},
    ],
)
async def test_invalid_date_range_is_rejected(api, data, params):
    response = await get(api, data, f"{DASHBOARD}/revenue", **params)

    assert response.status_code == 422
