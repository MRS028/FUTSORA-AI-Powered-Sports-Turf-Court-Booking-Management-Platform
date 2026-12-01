"""The operational report that staff are also allowed to see."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import require_role
from app.modules.reports.dependencies import ReportServiceDep
from app.modules.reports.schemas.report import DailyReport
from app.modules.users.models import UserRole

router = APIRouter(
    prefix="/reports",
    tags=["reports"],
    dependencies=[Depends(require_role(UserRole.ADMIN, UserRole.STAFF))],
)


@router.get("/daily", response_model=DailyReport)
async def daily_report(
    service: ReportServiceDep,
    day: Annotated[date | None, Query(alias="date", description="default: today")] = None,
) -> DailyReport:
    return await service.daily_report(day)
