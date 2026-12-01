"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core import health
from app.core.config import get_settings
from app.core.database import close_database
from app.core.exception_handlers import register_exception_handlers
from app.core.logging import setup_logging
from app.modules.auth.controllers import auth_controller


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
    for router in (health.router, auth_controller.router):
        app.include_router(router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
