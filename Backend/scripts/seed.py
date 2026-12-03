"""Fill the database with DEMO data. These are not real venues or real policies.

Safe to run many times: existing records are left as they are.

Run from the repository root:
    uv run --directory Backend python -m scripts.seed

Demo user accounts are created only when SEED_PASSWORD is set in .env.
"""

import asyncio
import sys
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import close_database, get_session_factory
from app.core.security import hash_password
from app.models import Base  # noqa: F401  (loads all models before the first query)
from app.modules.courts.models import Court, DayType, PriceRule, SportType
from app.modules.memberships.models import Membership
from app.modules.users.models import User, UserRole
from app.modules.users.repositories.user_repository import UserRepository
from app.modules.venues.models import Venue, VenuePolicy

DEMO_VENUES: list[dict[str, Any]] = [
    {
        "name": "Demo Kickoff Arena",
        "area": "Uttara",
        "address": "Demo address, Sector 0, Uttara, Dhaka",
        "open_time": time(6),
        "close_time": time(0),
        "slot_minutes": 90,
        "courts": [
            ("Futsal Turf A", SportType.FUTSAL, 12, "1500"),
            ("Futsal Turf B", SportType.FUTSAL, 12, "1500"),
            ("Cricket Turf", SportType.CRICKET, 16, "2500"),
        ],
    },
    {
        "name": "Demo Smash Court",
        "area": "Mirpur",
        "address": "Demo address, Block Z, Mirpur, Dhaka",
        "open_time": time(8),
        "close_time": time(23),
        "slot_minutes": 90,
        "courts": [
            ("Badminton 1", SportType.BADMINTON, 4, "500"),
            ("Badminton 2", SportType.BADMINTON, 4, "500"),
        ],
    },
]

# demo values only, a real venue owner sets their own policy
DEMO_POLICY = {
    "advance_percent": Decimal("30"),
    "cancellation_window_hours": 24,
    "refund_percent": Decimal("80"),
    "hold_minutes": 15,
}

# (day type, start, end, multiplier of the base price)
DEMO_PRICE_RULES = [
    (DayType.WEEKDAY, time(18), time(22), Decimal("1.30")),
    (DayType.WEEKEND, time(8), time(22), Decimal("1.40")),
]

DEMO_USERS = [
    ("demo.admin@example.com", "Demo Admin", UserRole.ADMIN),
    ("demo.staff@example.com", "Demo Staff", UserRole.STAFF),
    ("demo.player@example.com", "Demo Player", UserRole.PLAYER),
]


async def seed_venues(session: AsyncSession, created: dict[str, int]) -> list[Venue]:
    venues = []
    for data in DEMO_VENUES:
        fields = {key: value for key, value in data.items() if key != "courts"}
        venue = await session.scalar(select(Venue).where(Venue.name == fields["name"]))
        if venue is None:
            venue = Venue(**fields)
            session.add(venue)
            await session.flush()
            session.add(VenuePolicy(venue_id=venue.id, **DEMO_POLICY))
            created["venues"] += 1
        venues.append(venue)

        for name, sport, capacity, price in data["courts"]:
            await seed_court(session, venue.id, name, sport, capacity, Decimal(price), created)
    return venues


async def seed_court(
    session: AsyncSession,
    venue_id: int,
    name: str,
    sport: SportType,
    capacity: int,
    base_price: Decimal,
    created: dict[str, int],
) -> None:
    exists = await session.scalar(
        select(Court.id).where(Court.venue_id == venue_id, Court.name == name)
    )
    if exists:
        return

    court = Court(
        venue_id=venue_id,
        name=name,
        sport_type=sport,
        capacity=capacity,
        base_price=base_price,
    )
    session.add(court)
    await session.flush()
    for day_type, start, end, multiplier in DEMO_PRICE_RULES:
        price = (base_price * multiplier).quantize(Decimal("0.01"))
        session.add(
            PriceRule(
                court_id=court.id, day_type=day_type, start_time=start, end_time=end, price=price
            )
        )
    created["courts"] += 1


async def seed_users(
    session: AsyncSession, password: str, venues: list[Venue], created: dict[str, int]
) -> None:
    users = UserRepository(session)
    for email, name, role in DEMO_USERS:
        if await users.get_by_email(email):
            continue
        users.add(
            User(
                name=name,
                email=email,
                phone="01700000000",
                password_hash=hash_password(password),
                role=role,
                email_verified_at=datetime.now(UTC),
            )
        )
        created["users"] += 1
    await session.flush()

    # the demo player gets a membership in the first venue
    player = await users.get_by_email("demo.player@example.com")
    assert player is not None
    exists = await session.scalar(
        select(Membership.id).where(
            Membership.user_id == player.id, Membership.venue_id == venues[0].id
        )
    )
    if not exists:
        session.add(
            Membership(
                user_id=player.id,
                venue_id=venues[0].id,
                discount_percent=Decimal("10"),
                valid_from=date.today(),
                valid_to=date.today() + timedelta(days=180),
            )
        )
        created["memberships"] += 1


async def seed(session: AsyncSession, password: str | None) -> dict[str, int]:
    """Create what is missing and return how many records were created."""
    created = {"venues": 0, "courts": 0, "users": 0, "memberships": 0}
    venues = await seed_venues(session, created)
    if password:
        await seed_users(session, password, venues, created)
    await session.commit()  # sob ekta transaction e, majhpothe fail korle kichui thakbe na
    return created


async def main() -> int:
    settings = get_settings()
    if settings.is_production:
        print("Demo data must not be added to a production database.")
        return 1

    password = settings.seed_password.get_secret_value() if settings.seed_password else None
    if password and len(password) < 8:
        print("SEED_PASSWORD must have at least 8 characters.")
        return 1

    try:
        async with get_session_factory()() as session:
            created = await seed(session, password)
    finally:
        await close_database()

    print("Created:", ", ".join(f"{count} {name}" for name, count in created.items()))
    if not password:
        print("No demo users: set SEED_PASSWORD in .env and run again.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
