"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mcp.server.transport_security import TransportSecuritySettings

from app import models  # noqa: F401  (relationship gulor jonno sob model load hote hobe)
from app.core import health
from app.core.config import get_settings
from app.core.database import close_database
from app.core.exception_handlers import register_exception_handlers
from app.core.logging import setup_logging
from app.core.security_headers import SecurityHeadersMiddleware
from app.mcp_server.server import build_mcp_server
from app.modules.app_settings.controllers import settings_controller
from app.modules.auth.controllers import auth_controller
from app.modules.bookings.controllers import booking_controller
from app.modules.chat.controllers import chat_controller
from app.modules.contact.controllers import contact_controller
from app.modules.courts.controllers import court_controller
from app.modules.memberships.controllers import membership_controller
from app.modules.notifications.controllers import notification_controller
from app.modules.payments.controllers import (
    payment_controller,
    refund_controller,
    sslcommerz_controller,
)
from app.modules.pricing.controllers import price_adjustment_controller
from app.modules.reports.controllers import (
    admin_list_controller,
    dashboard_controller,
    report_controller,
)
from app.modules.uploads.controllers import upload_controller
from app.modules.users.controllers import admin_user_controller, customer_controller
from app.modules.venues.controllers import venue_controller


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # MCP ke chalu rakhte tar session manager lifespan e chalate hoy
    async with app.state.mcp.session_manager.run():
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

    app.add_middleware(SecurityHeadersMiddleware, hsts=settings.is_production)
    register_exception_handlers(app)
    routers = (
        health.router,
        auth_controller.router,
        admin_user_controller.router,
        venue_controller.router,
        upload_controller.router,
        venue_controller.admin_router,
        court_controller.router,
        court_controller.price_rule_router,
        court_controller.admin_router,
        membership_controller.router,
        settings_controller.router,
        notification_controller.router,
        contact_controller.router,
        contact_controller.admin_router,
        price_adjustment_controller.router,
        booking_controller.router,
        booking_controller.slot_router,
        customer_controller.router,
        payment_controller.router,
        payment_controller.booking_router,
        sslcommerz_controller.router,
        refund_controller.payment_router,
        refund_controller.my_router,
        refund_controller.refund_router,
        refund_controller.admin_router,
        dashboard_controller.router,
        report_controller.router,
        admin_list_controller.router,
        chat_controller.router,
    )
    for router in routers:
        app.include_router(router, prefix=settings.api_v1_prefix)

    # MCP is the one endpoint outside /api/v1: clients expect it at /mcp
    app.state.mcp = build_mcp_server()
    security = None
    if settings.mcp_allowed_hosts:
        security = TransportSecuritySettings(
            allowed_hosts=settings.mcp_allowed_hosts,
            allowed_origins=[settings.frontend_url.rstrip("/")] if settings.frontend_url else [],
        )
    mcp_app = app.state.mcp.streamable_http_app(
        streamable_http_path="/mcp", transport_security=security
    )
    # route ta sorasori jog kori, mount korle /mcp theke /mcp/ e redirect hoy
    app.router.routes.extend(mcp_app.routes)
    return app


app = create_app()
