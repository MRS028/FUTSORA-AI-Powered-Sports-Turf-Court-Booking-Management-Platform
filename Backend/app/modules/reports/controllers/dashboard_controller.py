"""Admin dashboard. All figures are calculated here, not in the frontend."""

from fastapi import APIRouter, Query

from app.core.dependencies import ADMIN_ONLY
from app.modules.reports.dependencies import DateRangeDep, ReportServiceDep
from app.modules.reports.schemas.report import (
    BookingReport,
    CourtSummary,
    OccupancyReport,
    Overview,
    PaymentStatistics,
    RecentActivities,
    RevenueReport,
)

router = APIRouter(prefix="/admin/dashboard", tags=["admin: dashboard"], dependencies=ADMIN_ONLY)


@router.get("/overview", response_model=Overview)
async def overview(service: ReportServiceDep) -> Overview:
    return await service.overview()


@router.get("/revenue", response_model=RevenueReport)
async def revenue(service: ReportServiceDep, period: DateRangeDep) -> RevenueReport:
    return await service.revenue(period.date_from, period.date_to)


@router.get("/bookings", response_model=BookingReport)
async def bookings(service: ReportServiceDep, period: DateRangeDep) -> BookingReport:
    return await service.bookings(period.date_from, period.date_to)


@router.get("/courts", response_model=list[CourtSummary])
async def courts(service: ReportServiceDep, period: DateRangeDep) -> list[CourtSummary]:
    return await service.courts(period.date_from, period.date_to)


@router.get("/occupancy", response_model=OccupancyReport)
async def occupancy(service: ReportServiceDep, period: DateRangeDep) -> OccupancyReport:
    return await service.occupancy(period.date_from, period.date_to)


@router.get("/payment-statistics", response_model=PaymentStatistics)
async def payment_statistics(service: ReportServiceDep, period: DateRangeDep) -> PaymentStatistics:
    return await service.payment_statistics(period.date_from, period.date_to)


@router.get("/recent-activities", response_model=RecentActivities)
async def recent_activities(
    service: ReportServiceDep, limit: int = Query(10, ge=1, le=50)
) -> RecentActivities:
    return await service.recent_activities(limit)
