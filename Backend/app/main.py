"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (relationship gulor jonno sob model load hote hobe)
from app.core import health
from app.core.config import get_settings
from app.core.database import close_database
from app.core.exception_handlers import register_exception_handlers
from app.core.logging import setup_logging
from app.modules.auth.controllers import auth_controller
from app.modules.bookings.controllers import booking_controller
from app.modules.chat.controllers import chat_controller
from app.modules.courts.controllers import court_controller
from app.modules.memberships.controllers import membership_controller
from app.modules.payments.controllers import (
    payment_controller,
    refund_controller,
    sslcommerz_controller,
)
from app.modules.reports.controllers import (
    admin_list_controller,
    dashboard_controller,
    report_controller,
)
from app.modules.users.controllers import admin_user_controller, customer_controller
from app.modules.venues.controllers import venue_controller


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await close_database()


def create_app() -> FastAPI:
    settings = get_settings()  # fails here if required configuration is missing
    setup_logging("DEBUG" if settings.debug else settings.log_level)

    # API docs are hidden in production
    show_docs = not settings.is_production
    app = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
        docs_url="/docs" if show_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if show_docs else None,
    )

    if settings.frontend_url:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[settings.frontend_url.rstrip("/")],
            allow_methods=["*"],
            allow_headers=["Authorization", "Content-Type"],
        )

    register_exception_handlers(app)
    routers = (
        health.router,
        auth_controller.router,
        admin_user_controller.router,
        venue_controller.router,
        venue_controller.admin_router,
        court_controller.router,
        court_controller.price_rule_router,
        court_controller.admin_router,
        membership_controller.router,
        booking_controller.router,
        booking_controller.slot_router,
        customer_controller.router,
        payment_controller.router,
        payment_controller.booking_router,
        sslcommerz_controller.router,
        refund_controller.payment_router,
        refund_controller.refund_router,
        refund_controller.admin_router,
        dashboard_controller.router,
        report_controller.router,
        admin_list_controller.router,
        chat_controller.router,
    )
    for router in routers:
        app.include_router(router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
