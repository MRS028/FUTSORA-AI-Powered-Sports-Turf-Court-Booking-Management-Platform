import asyncio
from datetime import UTC, date, datetime, time
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.modules.bookings.models import Booking, BookingStatus
from app.modules.courts.models import Court
from app.modules.knowledge.models import EMBEDDING_DIMENSION, KnowledgeChunk
from app.modules.memberships.models import Membership
from app.modules.users.models import User
from app.modules.venues.models import Venue


def new_user(email: str = "player@example.com") -> User:
    return User(name="Player", email=email, phone="01700000000", password_hash="not-a-real-hash")


@pytest.fixture
async def setup_data(session_factory):
    """One venue with two courts and one player."""
    async with session_factory() as session:
        venue = Venue(
            name="Demo Arena",
            area="Uttara",
            address="Demo address",
            open_time=time(6),
            close_time=time(23),
            slot_minutes=60,
        )
        user = new_user()
        session.add_all([venue, user])
        await session.flush()

        courts = [
            Court(
                venue_id=venue.id,
                name=name,
                sport_type="futsal",
                capacity=12,
                base_price=Decimal("1500.00"),
            )
            for name in ("Court A", "Court B")
        ]
        session.add_all(courts)
        await session.commit()
        return {"venue": venue, "user": user, "courts": courts}


def new_booking(data, start_hour: int, end_hour: int, court_index: int = 0, **extra) -> Booking:
    return Booking(
        court_id=data["courts"][court_index].id,
        user_id=data["user"].id,
        created_by=data["user"].id,
        start_at=datetime(2027, 1, 5, start_hour, tzinfo=UTC),
        end_at=datetime(2027, 1, 5, end_hour, tzinfo=UTC),
        total_price=Decimal("1500.00"),
        **extra,
    )


async def save(session_factory, record) -> None:
    async with session_factory() as session:
        session.add(record)
        await session.commit()


async def test_overlapping_booking_is_rejected(session_factory, setup_data):
    await save(session_factory, new_booking(setup_data, 10, 12))

    with pytest.raises(IntegrityError, match="bookings_no_overlap"):
        await save(session_factory, new_booking(setup_data, 11, 13))


async def test_back_to_back_bookings_are_allowed(session_factory, setup_data):
    await save(session_factory, new_booking(setup_data, 10, 11))
    await save(session_factory, new_booking(setup_data, 11, 12))


async def test_same_time_on_another_court_is_allowed(session_factory, setup_data):
    await save(session_factory, new_booking(setup_data, 10, 11, court_index=0))
    await save(session_factory, new_booking(setup_data, 10, 11, court_index=1))


async def test_cancelled_booking_frees_the_slot(session_factory, setup_data):
    await save(session_factory, new_booking(setup_data, 10, 11, status=BookingStatus.CANCELLED))
    await save(session_factory, new_booking(setup_data, 10, 11))


async def test_only_one_of_two_concurrent_bookings_succeeds(session_factory, setup_data):
    results = await asyncio.gather(
        save(session_factory, new_booking(setup_data, 15, 16)),
        save(session_factory, new_booking(setup_data, 15, 16)),
        return_exceptions=True,
    )

    assert sum(result is None for result in results) == 1
    async with session_factory() as session:
        assert len((await session.scalars(select(Booking))).all()) == 1


async def test_booking_cannot_end_before_it_starts(session_factory, setup_data):
    with pytest.raises(IntegrityError):
        await save(session_factory, new_booking(setup_data, 12, 11))


async def test_new_user_is_an_active_player(session_factory):
    await save(session_factory, new_user())

    async with session_factory() as session:
        user = (await session.scalars(select(User))).one()
    assert user.role == "player"
    assert user.is_active is True


@pytest.mark.parametrize("second_email", ["player@example.com", "PLAYER@example.com"])
async def test_email_cannot_be_registered_twice(session_factory, second_email):
    await save(session_factory, new_user())

    with pytest.raises(IntegrityError):
        await save(session_factory, new_user(second_email))


async def test_memberships_of_same_venue_cannot_overlap(session_factory, setup_data):
    def membership(valid_from: date, valid_to: date) -> Membership:
        return Membership(
            user_id=setup_data["user"].id,
            venue_id=setup_data["venue"].id,
            discount_percent=Decimal("10"),
            valid_from=valid_from,
            valid_to=valid_to,
        )

    await save(session_factory, membership(date(2027, 1, 1), date(2027, 1, 31)))

    with pytest.raises(IntegrityError, match="memberships_no_overlap"):
        await save(session_factory, membership(date(2027, 1, 31), date(2027, 2, 28)))


async def test_vector_search_returns_the_closest_chunk(session_factory):
    def chunk(index: int, position: int) -> KnowledgeChunk:
        vector = [0.0] * EMBEDDING_DIMENSION
        vector[position] = 1.0
        return KnowledgeChunk(
            source="demo.md",
            title="Demo",
            chunk_index=index,
            content=f"chunk {index}",
            embedding=vector,
        )

    await save(session_factory, chunk(0, position=0))
    await save(session_factory, chunk(1, position=1))
    query = [0.0] * EMBEDDING_DIMENSION
    query[1] = 1.0

    async with session_factory() as session:
        statement = select(KnowledgeChunk).order_by(KnowledgeChunk.embedding.cosine_distance(query))
        closest = (await session.scalars(statement.limit(1))).one()
    assert closest.chunk_index == 1

    # same source and chunk number cannot be stored twice
    with pytest.raises(IntegrityError):
        await save(session_factory, chunk(0, position=2))
