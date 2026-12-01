from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.modules.bookings.schemas.booking import VenueDateTime


class Money(BaseModel):
    """Received, returned and the difference, in BDT."""

    gross: Decimal
    refunds: Decimal
    net: Decimal


class AmountByGroup(BaseModel):
    group: str
    count: int
    amount: Decimal


class Overview(BaseModel):
    date: date
    total_venues: int
    active_courts: int
    total_users: int
    total_bookings: int
    todays_bookings: int
    pending_bookings: int
    completed_bookings: int
    cancelled_bookings: int
    successful_payments: int
    pending_payments: int
    failed_payments: int
    refunded_count: int
    refunded_amount: Decimal
    todays_revenue: Money
    monthly_revenue: Money
    utilization_percent_last_30_days: Decimal


class RevenueDay(Money):
    date: date


class RevenueCourt(Money):
    court_id: int
    court_name: str
    venue_name: str


class RevenueReport(BaseModel):
    date_from: date
    date_to: date
    total: Money
    by_date: list[RevenueDay]
    by_court: list[RevenueCourt]


class DayCount(BaseModel):
    date: date
    bookings: int


class BookingReport(BaseModel):
    date_from: date
    date_to: date
    total: int
    by_status: dict[str, int]
    by_date: list[DayCount]


class CourtUsage(BaseModel):
    court_id: int
    court_name: str
    venue_name: str
    sport_type: str
    bookings: int
    booked_hours: Decimal
    available_hours: Decimal
    utilization_percent: Decimal


class OccupancyReport(BaseModel):
    date_from: date
    date_to: date
    utilization_percent: Decimal
    courts: list[CourtUsage]


class CourtSummary(CourtUsage):
    net_revenue: Decimal


class PaymentStatistics(BaseModel):
    date_from: date
    date_to: date
    by_status: list[AmountByGroup]
    by_gateway: list[AmountByGroup]
    refunds_by_status: list[AmountByGroup]


class RecentBooking(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    customer_name: str
    court_name: str
    start_at: VenueDateTime
    total_price: Decimal
    created_at: VenueDateTime


class RecentPayment(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    customer_name: str
    amount: Decimal
    status: str
    gateway: str
    updated_at: VenueDateTime


class RecentActivities(BaseModel):
    bookings: list[RecentBooking]
    payments: list[RecentPayment]


class DailyReport(BaseModel):
    """Operational summary of one day, for staff and admin."""

    date: date
    bookings_by_status: dict[str, int]
    revenue: Money
    payments_by_method: list[AmountByGroup]
