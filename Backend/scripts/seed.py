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
from app.integrations.storage.cloudinary import CloudinaryStore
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
        "open_time": time(0),
        "close_time": time(0),  # 00:00 - 00:00 = open 24 hours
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
    {
        "name": "Demo Green Valley Sports Complex",
        "area": "Dhanmondi",
        "address": "Demo address, Road 0, Dhanmondi, Dhaka",
        "open_time": time(0),
        "close_time": time(0),  # 00:00 - 00:00 = open 24 hours
        "slot_minutes": 90,
        "courts": [
            ("Football Ground 1", SportType.FOOTBALL, 22, "4000"),
            ("Futsal Court", SportType.FUTSAL, 12, "1800"),
        ],
    },
    {
        "name": "Demo Banani Futsal Hub",
        "area": "Banani",
        "address": "Demo address, Road 0, Banani, Dhaka",
        "open_time": time(0),
        "close_time": time(0),  # 00:00 - 00:00 = open 24 hours
        "slot_minutes": 90,
        "courts": [
            ("Hub Turf 1", SportType.FUTSAL, 12, "2000"),
            ("Hub Turf 2", SportType.FUTSAL, 12, "2000"),
            ("Hub Turf 3", SportType.FUTSAL, 10, "1700"),
        ],
    },
    {
        "name": "Demo Gulshan Badminton Club",
        "area": "Gulshan",
        "address": "Demo address, Avenue 0, Gulshan, Dhaka",
        "open_time": time(0),
        "close_time": time(0),  # 00:00 - 00:00 = open 24 hours
        "slot_minutes": 90,
        "courts": [
            ("Court 1", SportType.BADMINTON, 4, "700"),
            ("Court 2", SportType.BADMINTON, 4, "700"),
            ("Court 3", SportType.BADMINTON, 4, "600"),
        ],
    },
    {
        "name": "Demo Mohammadpur Cricket Nets",
        "area": "Mohammadpur",
        "address": "Demo address, Town Hall, Mohammadpur, Dhaka",
        "open_time": time(6),
        "close_time": time(21),
        "slot_minutes": 90,
        "courts": [
            ("Net Ground A", SportType.CRICKET, 14, "2200"),
            ("Net Ground B", SportType.CRICKET, 14, "2000"),
        ],
    },
    {
        "name": "Demo Bashundhara Arena",
        "area": "Bashundhara",
        "address": "Demo address, Block 0, Bashundhara R/A, Dhaka",
        "open_time": time(0),
        "close_time": time(0),  # 00:00 - 00:00 = open 24 hours
        "slot_minutes": 90,
        "courts": [
            ("Main Football Turf", SportType.FOOTBALL, 22, "4500"),
            ("Futsal Turf", SportType.FUTSAL, 12, "2200"),
            ("Badminton 1", SportType.BADMINTON, 4, "650"),
        ],
    },
    {
        "name": "Demo Chattogram Port Turf",
        "area": "Agrabad",
        "address": "Demo address, Agrabad C/A, Chattogram",
        "open_time": time(0),
        "close_time": time(0),  # 00:00 - 00:00 = open 24 hours
        "slot_minutes": 90,
        "courts": [
            ("Port Turf 1", SportType.FOOTBALL, 22, "3200"),
            ("Port Futsal", SportType.FUTSAL, 12, "1500"),
        ],
    },
    {
        "name": "Demo Sylhet Hills Ground",
        "area": "Zindabazar",
        "address": "Demo address, Zindabazar, Sylhet",
        "open_time": time(6),
        "close_time": time(21),
        "slot_minutes": 90,
        "courts": [
            ("Hills Cricket Ground", SportType.CRICKET, 16, "2400"),
            ("Hills Futsal", SportType.FUTSAL, 12, "1400"),
        ],
    },
    {
        "name": "Demo Rajshahi Padma Sports Park",
        "area": "Shaheb Bazar",
        "address": "Demo address, Shaheb Bazar, Rajshahi",
        "open_time": time(0),
        "close_time": time(0),  # 00:00 - 00:00 = open 24 hours
        "slot_minutes": 90,
        "courts": [
            ("Padma Football Field", SportType.FOOTBALL, 22, "2800"),
            ("Padma Badminton 1", SportType.BADMINTON, 4, "450"),
        ],
    },
    {
        "name": "Demo Khulna Riverside Futsal",
        "area": "Sonadanga",
        "address": "Demo address, Sonadanga, Khulna",
        "open_time": time(0),
        "close_time": time(0),  # 00:00 - 00:00 = open 24 hours
        "slot_minutes": 90,
        "courts": [
            ("Riverside Turf 1", SportType.FUTSAL, 12, "1300"),
            ("Riverside Turf 2", SportType.FUTSAL, 12, "1300"),
        ],
    },
    {
        "name": "Demo Uttara Pro Cricket Academy",
        "area": "Uttara",
        "address": "Demo address, Sector 0, Uttara, Dhaka",
        "open_time": time(0),
        "close_time": time(0),  # 00:00 - 00:00 = open 24 hours
        "slot_minutes": 90,
        "courts": [
            ("Academy Turf 1", SportType.CRICKET, 16, "2600"),
            ("Academy Turf 2", SportType.CRICKET, 16, "2600"),
            ("Academy Badminton", SportType.BADMINTON, 4, "550"),
        ],
    },
]

# invented demo texts: description, phone, facilities (not real businesses)
DEMO_DETAILS: dict[str, tuple[str, str, list[str]]] = {
    "Demo Kickoff Arena": (
        "Open all day and night futsal and cricket turfs in Uttara, popular for office team games.",
        "01700000001",
        ["Floodlights", "Parking", "Changing room", "Drinking water"],
    ),
    "Demo Smash Court": (
        "Indoor badminton courts with wooden flooring and good lighting.",
        "01700000002",
        ["Indoor", "Changing room", "Racket rental", "Drinking water"],
    ),
    "Demo Green Valley Sports Complex": (
        "A full size football ground and a futsal court close to Dhanmondi lake.",
        "01700000003",
        ["Floodlights", "Parking", "Washroom", "Cafeteria"],
    ),
    "Demo Banani Futsal Hub": (
        "Three artificial turf futsal courts in the middle of Banani, open all day.",
        "01700000004",
        ["Floodlights", "Parking", "Changing room", "Shower"],
    ),
    "Demo Gulshan Badminton Club": (
        "Three air conditioned badminton courts for players of every level.",
        "01700000005",
        ["Air conditioning", "Indoor", "Racket rental", "Parking"],
    ),
    "Demo Mohammadpur Cricket Nets": (
        "Practice nets for batters and bowlers, with a coach available on request.",
        "01700000006",
        ["Practice nets", "Washroom", "Drinking water"],
    ),
    "Demo Bashundhara Arena": (
        "A big football turf, a futsal turf and a badminton court in one place.",
        "01700000007",
        ["Floodlights", "Parking", "Cafeteria", "Shower", "First aid"],
    ),
    "Demo Chattogram Port Turf": (
        "Football and futsal turfs in Agrabad, a short walk from the port area.",
        "01700000008",
        ["Floodlights", "Washroom", "Drinking water"],
    ),
    "Demo Sylhet Hills Ground": (
        "A cricket ground and futsal court with a view of the hills, for day games.",
        "01700000009",
        ["Washroom", "Parking", "Drinking water"],
    ),
    "Demo Rajshahi Padma Sports Park": (
        "A grass football field and badminton courts near the Padma river.",
        "01700000010",
        ["Floodlights", "Parking", "Washroom"],
    ),
    "Demo Khulna Riverside Futsal": (
        "Two futsal turfs by the river, open all day.",
        "01700000011",
        ["Floodlights", "Washroom", "Drinking water"],
    ),
    "Demo Uttara Pro Cricket Academy": (
        "Cricket turfs and a badminton hall, used for coaching and weekend matches.",
        "01700000012",
        ["Floodlights", "Parking", "Coaching", "Changing room"],
    ),
}

# demo terms only, a real venue writes its own
NEW_LINE = chr(10)
DEMO_TERMS = NEW_LINE.join(
    [
        "DEMO TERMS - not a real agreement.",
        "1. Arrive 10 minutes before your slot. A late start does not extend the slot.",
        "2. Pay the advance to keep the booking. Unpaid bookings are released after the hold time.",
        "3. Cancellation and refund follow the venue's policy shown on the booking page.",
        "4. Use the right shoes for the surface. Metal studs are not allowed on turf.",
        "5. The venue is not responsible for lost items. Damage is paid by the booker.",
        "6. The venue may cancel a slot for weather or safety and will refund the full amount.",
    ]
)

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
        if venue.description is None and fields["name"] in DEMO_DETAILS:
            venue.description, venue.phone, venue.facilities = DEMO_DETAILS[fields["name"]]
            venue.terms = DEMO_TERMS

        for name, sport, capacity, price in data["courts"]:
            await seed_court(session, venue.id, name, sport, capacity, Decimal(price), created)
    return venues


async def seed_photos(session: AsyncSession, venues: list[Venue], created: dict[str, int]) -> None:
    """Draw and upload demo pictures for venues and courts that have none (needs Cloudinary)."""
    settings = get_settings()
    if not settings.cloudinary_enabled:
        print("Cloudinary is not set in .env: venues are created without pictures.")
        return
    from scripts.demo_images import make_image  # Pillow is a dev dependency

    store = CloudinaryStore(settings)
    sport_pictures: dict[str, str] = {}  # one picture per sport is enough for the courts
    for venue in venues:
        courts = list(await session.scalars(select(Court).where(Court.venue_id == venue.id)))
        if venue.image_url is None and courts:
            sport = str(courts[0].sport_type)
            picture = make_image(venue.name.removeprefix("Demo "), f"{venue.area} - {sport}", sport)
            venue.image_url = await store.upload(picture, f"venue-{venue.id}.jpg")
            created["photos"] += 1
        for court in courts:
            if court.image_url is not None:
                continue
            sport = str(court.sport_type)
            if sport not in sport_pictures:
                picture = make_image(f"{sport.title()} court", "FUTSORA demo", sport)
                sport_pictures[sport] = await store.upload(picture, f"court-{sport}.jpg")
                created["photos"] += 1
            court.image_url = sport_pictures[sport]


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


async def seed(
    session: AsyncSession, password: str | None, with_photos: bool = False
) -> dict[str, int]:
    """Create what is missing and return how many records were created."""
    created = {"venues": 0, "courts": 0, "users": 0, "memberships": 0, "photos": 0}
    venues = await seed_venues(session, created)
    if with_photos:  # uploads to Cloudinary, so the tests leave it off
        await seed_photos(session, venues, created)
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
            created = await seed(session, password, with_photos=True)
    finally:
        await close_database()

    print("Created:", ", ".join(f"{count} {name}" for name, count in created.items()))
    if not password:
        print("No demo users: set SEED_PASSWORD in .env and run again.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
