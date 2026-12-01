from datetime import date
from typing import Annotated

from fastapi import Depends, Query

from app.core.dependencies import DbSession
from app.modules.reports.services.report_service import ReportService


def get_report_service(session: DbSession) -> ReportService:
    return ReportService(session)


class DateRange:
    def __init__(
        self,
        date_from: Annotated[
            date | None, Query(description="default: 29 days before date_to")
        ] = None,
        date_to: Annotated[date | None, Query(description="default: today")] = None,
    ) -> None:
        self.date_from = date_from
        self.date_to = date_to


ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
DateRangeDep = Annotated[DateRange, Depends()]
