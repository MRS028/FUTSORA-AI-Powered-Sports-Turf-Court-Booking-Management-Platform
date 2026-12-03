"""The tools of the assistant. Each one only calls an existing service and shapes the result.

The chat assistant and the MCP server both use these functions.

Nothing here creates, changes or cancels anything: propose_booking only prepares a booking that
the user must confirm with a button. Names, emails and phone numbers are never
returned, because the result is sent to the LLM provider.
"""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.pagination import PageParams
from app.modules.bookings.models import Booking
from app.modules.bookings.repositories.booking_repository import BookingFilters
from app.modules.bookings.services.availability_service import AvailabilityService
from app.modules.bookings.services.booking_service import BookingService
from app.modules.bookings.services.pricing_service import PricingService
from app.modules.chat.schemas.tools import (
    BookingStatusArgs,
    DailyRevenueArgs,
    FindCourtsArgs,
    FreeSlotsArgs,
    PriceQuoteArgs,
    ProposeBookingArgs,
    RequestLoginArgs,
)
from app.modules.courts.schemas.court import CourtFilters
from app.modules.courts.services.court_service import CourtService
from app.modules.payments.services.payment_service import PaymentService
from app.modules.reports.services.report_service import ReportService
from app.modules.users.models import User
from app.modules.venues.services.venue_service import VenueService

MAX_COURTS = 50
RECENT_BOOKINGS = 5


def local_text(moment: datetime) -> str:
    return moment.astimezone(get_settings().timezone).strftime("%Y-%m-%d %H:%M")


def in_venue_time(moment: datetime) -> datetime:
    # model timezone chara time dile venue time dhore nei
    if moment.tzinfo is None:
        return moment.replace(tzinfo=get_settings().timezone)
    return moment


async def find_courts(session: AsyncSession, user: User | None, args: FindCourtsArgs) -> dict:
    courts, total = await CourtService(session).list_courts(
        PageParams(page=1, size=MAX_COURTS), CourtFilters(sport_type=args.sport_type)
    )
    venues, _ = await VenueService(session).list_venues(
        PageParams(page=1, size=100), search=None, area=None, is_active=True
    )
    venue_by_id = {venue.id: venue for venue in venues}

    items = []
    for court in courts:
        venue = venue_by_id.get(court.venue_id)
        if venue is None:
            continue
        items.append(
            {
                "court_id": court.id,
                "court": court.name,
                "sport": court.sport_type,
                "capacity": court.capacity,
                "base_price_per_slot_bdt": str(court.base_price),
                "venue": venue.name,
                "area": venue.area,
                "open": venue.open_time.strftime("%H:%M"),
                "close": venue.close_time.strftime("%H:%M"),
                "open_24_hours": venue.open_24_hours,
                "slot_minutes": venue.slot_minutes,
            }
        )
    return {"courts": items, "more_courts_exist": total > MAX_COURTS}


async def free_slots(session: AsyncSession, user: User | None, args: FreeSlotsArgs) -> dict:
    slots = await AvailabilityService(session).day_availability(args.court_id, args.day)
    return {
        "court_id": args.court_id,
        "day": args.day.isoformat(),
        "free_slots": [
            {
                "start_at": local_text(slot.start_at),
                "end_at": local_text(slot.end_at),
                "price_bdt": str(slot.price),
            }
            for slot in slots
            if slot.is_available
        ],
    }


async def price_quote(session: AsyncSession, user: User | None, args: PriceQuoteArgs) -> dict:
    # login thakle nijer membership discount dhora hoy, na thakle (MCP) discount chara dam
    user_id = user.id if user else 0
    quote = await PricingService(session).quote(
        args.court_id, in_venue_time(args.start_at), in_venue_time(args.end_at), user_id
    )
    return {
        "court_id": quote.court_id,
        "number_of_slots": len(quote.slots),
        "subtotal_bdt": str(quote.subtotal),
        "membership_discount_percent": str(quote.discount_percent),
        "discount_bdt": str(quote.discount_amount),
        "total_bdt": str(quote.total_price),
        "advance_to_pay_bdt": str(quote.advance_amount),
    }


async def request_login(session: AsyncSession, user: User | None, args: RequestLoginArgs) -> dict:
    # the executor raises the login_required flag; a signed in user needs nothing
    if user is not None:
        return {"message": "The user is already signed in."}
    return {"message": "A Sign in button is shown to the user. Ask them to sign in to continue."}


async def propose_booking(session: AsyncSession, user: User, args: ProposeBookingArgs) -> dict:
    """Prepare a booking for the user to confirm. This books nothing."""
    start, end = in_venue_time(args.start_at), in_venue_time(args.end_at)
    quote = await PricingService(session).quote(args.court_id, start, end, user.id)
    # every slot of the range must exist and be free, otherwise there is nothing to confirm
    day_slots = await AvailabilityService(session).day_availability(
        args.court_id, start.astimezone(get_settings().timezone).date()
    )
    chosen = [slot for slot in day_slots if slot.start_at >= start and slot.end_at <= end]
    if not chosen or chosen[0].start_at != start or chosen[-1].end_at != end:
        return {"error": "This time range does not match the slots of the court."}
    if not all(slot.is_available for slot in chosen):
        return {"error": "Some of these slots are already taken. Check free_slots."}
    court = await CourtService(session).get_court(args.court_id)
    venue = await VenueService(session).get_venue(court.venue_id)
    proposal = {
        "court_id": court.id,
        "court": court.name,
        "venue": venue.name,
        "venue_id": venue.id,
        "terms_required": bool((venue.terms or "").strip()),
        "start_at": start.astimezone(get_settings().timezone).strftime("%Y-%m-%dT%H:%M"),
        "end_at": end.astimezone(get_settings().timezone).strftime("%Y-%m-%dT%H:%M"),
        "total_bdt": str(quote.total_price),
        "advance_to_pay_bdt": str(quote.advance_amount),
    }
    return {
        "proposal": proposal,
        "note": "Nothing is booked yet. The user must press the Confirm button shown under "
        "your answer. Tell the user to check the details and confirm.",
    }


async def booking_status(session: AsyncSession, user: User, args: BookingStatusArgs) -> dict:
    bookings = BookingService(session)
    if args.booking_id is not None:
        booking = await bookings.get_booking(user, args.booking_id)  # checks ownership
        return {"bookings": [await _describe_booking(session, user, booking)]}

    # id na dile sudhu nijer booking, staff holeo
    recent, _ = await bookings.list_bookings(
        user, PageParams(page=1, size=RECENT_BOOKINGS), BookingFilters(user_id=user.id)
    )
    return {"bookings": [await _describe_booking(session, user, item) for item in recent]}


async def _describe_booking(session: AsyncSession, user: User, booking: Booking) -> dict:
    court = await CourtService(session).get_court(booking.court_id)
    venue = await VenueService(session).get_venue(court.venue_id)
    payments, _ = await PaymentService(session).list_for_booking(
        user, booking.id, PageParams(page=1, size=20)
    )
    return {
        "booking_id": booking.id,
        "venue": venue.name,
        "court": court.name,
        "start_at": local_text(booking.start_at),
        "end_at": local_text(booking.end_at),
        "status": booking.status,
        "total_bdt": str(booking.total_price),
        "advance_paid_bdt": str(booking.advance_paid),
        "payments": [
            {
                "amount_bdt": str(payment.amount),
                "type": payment.payment_type,
                "method": payment.method,
                "status": payment.status,
            }
            for payment in payments
        ],
    }


async def daily_revenue(session: AsyncSession, user: User | None, args: DailyRevenueArgs) -> dict:
    report = await ReportService(session).daily_report(args.day)
    return report.model_dump(mode="json")
