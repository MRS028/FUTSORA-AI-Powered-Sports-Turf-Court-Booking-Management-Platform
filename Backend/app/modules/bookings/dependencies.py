from typing import Annotated

from fastapi import Depends

from app.core.dependencies import DbSession
from app.modules.bookings.services.availability_service import AvailabilityService
from app.modules.bookings.services.booking_service import BookingService
from app.modules.bookings.services.invoice_service import InvoiceService
from app.modules.bookings.services.pricing_service import PricingService


def get_booking_service(session: DbSession) -> BookingService:
    return BookingService(session)


def get_pricing_service(session: DbSession) -> PricingService:
    return PricingService(session)


def get_availability_service(session: DbSession) -> AvailabilityService:
    return AvailabilityService(session)


def get_invoice_service(session: DbSession) -> InvoiceService:
    return InvoiceService(session)


BookingServiceDep = Annotated[BookingService, Depends(get_booking_service)]
PricingServiceDep = Annotated[PricingService, Depends(get_pricing_service)]
AvailabilityServiceDep = Annotated[AvailabilityService, Depends(get_availability_service)]
InvoiceServiceDep = Annotated[InvoiceService, Depends(get_invoice_service)]
