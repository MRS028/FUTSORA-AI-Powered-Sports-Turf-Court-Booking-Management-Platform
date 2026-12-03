"""Creating, reading, cancelling and updating bookings."""

import hashlib
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.pagination import PageParams
from app.modules.app_settings.services.runtime_settings import RuntimeSettings
from app.modules.bookings.models import Booking, BookingStatus
from app.modules.bookings.repositories.booking_repository import BookingFilters, BookingRepository
from app.modules.bookings.schemas.booking import BookingCreate
from app.modules.bookings.services.booking_rules import (
    check_cancellation_allowed,
    check_status_timing,
    check_transition,
)
from app.modules.bookings.services.notifications import queue_booking_confirmed
from app.modules.bookings.services.pricing_service import PricingService
from app.modules.courts.models import Court
from app.modules.courts.repositories.court_repository import CourtRepository
from app.modules.notifications.services import events
from app.modules.users.models import User, UserRole
from app.modules.users.repositories.user_repository import UserRepository
from app.modules.venues.repositories.venue_repository import VenueRepository

SLOT_TAKEN_MESSAGE = "This time slot is already booked"
# PostgreSQL error codes: exclusion constraint broken, and deadlock between two inserts
SLOT_CONFLICT_CODES = {"23P01", "40P01"}


def is_staff(user: User) -> bool:
    return user.role in (UserRole.ADMIN, UserRole.STAFF)


class BookingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.bookings = BookingRepository(session)
        self.pricing = PricingService(session)
        self.courts = CourtRepository(session)
        self.users = UserRepository(session)
        self.venues = VenueRepository(session)

    async def create_booking(self, actor: User, data: BookingCreate) -> Booking:
        customer_id = await self._resolve_customer(actor, data.user_id)

        now = datetime.now(UTC)
        # staff walk-in customer er jonno cholti slot o book korte pare
        latest_allowed = data.end_at if is_staff(actor) else data.start_at
        if latest_allowed <= now:
            raise BusinessRuleError("This time has already passed")

        await self.bookings.cancel_expired_holds()
        await self._check_hold_limit(actor, customer_id)
        court = await self.pricing.get_bookable_court(data.court_id)
        quote = await self.pricing.quote_for_court(court, data.start_at, data.end_at, customer_id)

        # this check only gives a friendly answer; the database constraint is the real guard
        if await self.bookings.find_taken(court.id, data.start_at, data.end_at):
            raise ConflictError(SLOT_TAKEN_MESSAGE)

        policy = court.venue.policy
        assert policy is not None  # quote_for_court already rejected venues without a policy
        hold_expires_at = None
        if not is_staff(actor):
            hold_expires_at = now + timedelta(minutes=policy.hold_minutes)

        terms_accepted_at, terms_hash = self._check_terms(actor, customer_id, court, data)
        booking = Booking(
            terms_accepted_at=terms_accepted_at,
            terms_hash=terms_hash,
            court_id=court.id,
            user_id=customer_id,
            created_by=actor.id,
            start_at=data.start_at,
            end_at=data.end_at,
            status=BookingStatus.PENDING,
            total_price=quote.total_price,
            hold_expires_at=hold_expires_at,
        )
        self.bookings.add(booking)
        try:
            await self.session.flush()  # the booking needs its id for the message
            await events.booking_created(self.session, booking, actor)
            await self.session.commit()
        except DBAPIError as error:
            await self.session.rollback()
            if getattr(error.orig, "sqlstate", None) in SLOT_CONFLICT_CODES:
                raise ConflictError(SLOT_TAKEN_MESSAGE) from None
            raise

        await self.session.refresh(booking)
        return booking

    def _check_terms(
        self, actor: User, customer_id: int, court: Court, data: BookingCreate
    ) -> tuple[datetime | None, str | None]:
        """A player must accept the venue's terms; the time and a hash of the text are kept.

        Staff who book for a walk-in customer agree the terms in person, so nothing is asked.
        """
        terms = (court.venue.terms or "").strip()
        if not terms:
            return None, None
        if not data.accepted_terms:
            if is_staff(actor) and actor.id != customer_id:
                return None, None
            raise BusinessRuleError("Please accept the venue's terms and conditions to book")
        return datetime.now(UTC), hashlib.sha256(terms.encode()).hexdigest()

    async def _check_hold_limit(self, actor: User, customer_id: int) -> None:
        # keu jate onek slot ekshathe dhore na rakhe. Staff er walk-in booking e hold nei
        if is_staff(actor):
            return
        # the admin can change this limit in the settings page
        limit = int((await RuntimeSettings.load(self.session)).get("max_pending_bookings"))
        if await self.bookings.count_active_holds(customer_id) >= limit:
            raise BusinessRuleError(
                f"You already have {limit} unpaid bookings. Pay or cancel one before booking more"
            )

    async def list_bookings(
        self, actor: User, params: PageParams, filters: BookingFilters
    ) -> tuple[list[Booking], int]:
        if not is_staff(actor):
            # player filter e jai pathak, sudhu nijer booking e dekhbe
            filters = filters.model_copy(update={"user_id": actor.id})
        await self._expire_holds()
        return await self.bookings.list_bookings(params.offset, params.size, filters)

    async def get_booking(self, actor: User, booking_id: int) -> Booking:
        await self._expire_holds()
        booking = await self.bookings.get(booking_id)
        return self._check_access(actor, booking)

    async def cancel_booking(self, actor: User, booking_id: int) -> Booking:
        await self._expire_holds()
        booking = self._check_access(actor, await self.bookings.get_for_update(booking_id))

        court = await self.courts.get(booking.court_id)
        assert court is not None
        policy = await self.venues.get_policy(court.venue_id)
        window_hours = policy.cancellation_window_hours if policy else 0

        now = datetime.now(UTC)
        check_cancellation_allowed(actor.role, booking.status, booking.start_at, window_hours, now)
        booking.status = BookingStatus.CANCELLED
        booking.cancelled_at = now
        booking.cancelled_by = "staff" if is_staff(actor) else "customer"
        by_customer = actor.id == booking.user_id
        await events.booking_cancelled(self.session, booking, actor, by_customer)
        return await self._save(booking)

    async def change_status(self, booking_id: int, new_status: BookingStatus) -> Booking:
        """Staff and admin only; the controller checks the role."""
        if new_status == BookingStatus.CANCELLED:
            raise BusinessRuleError("Use the cancel endpoint to cancel a booking")

        await self._expire_holds()
        booking = await self.bookings.get_for_update(booking_id)
        if booking is None:
            raise NotFoundError("Booking not found")

        check_transition(booking.status, new_status)
        check_status_timing(new_status, booking.start_at, booking.end_at, datetime.now(UTC))
        booking.status = new_status
        if new_status == BookingStatus.CONFIRMED:
            booking.hold_expires_at = None
            queue_booking_confirmed(self.session, booking.id)
            await events.booking_confirmed(self.session, booking)
        return await self._save(booking)

    async def _resolve_customer(self, actor: User, requested_user_id: int | None) -> int:
        if requested_user_id is None or requested_user_id == actor.id:
            return actor.id
        if not is_staff(actor):
            raise ForbiddenError("You can only make bookings for yourself")

        customer = await self.users.get_by_id(requested_user_id)
        if customer is None or not customer.is_active:
            raise NotFoundError("Customer not found")
        return customer.id

    def _check_access(self, actor: User, booking: Booking | None) -> Booking:
        if booking is None:
            raise NotFoundError("Booking not found")
        if not is_staff(actor) and booking.user_id != actor.id:
            raise ForbiddenError("This booking belongs to another user")
        return booking

    async def _expire_holds(self) -> None:
        await self.bookings.cancel_expired_holds()
        await self.session.commit()

    async def _save(self, booking: Booking) -> Booking:
        await self.session.commit()
        await self.session.refresh(booking)
        return booking
