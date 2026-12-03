from fastapi import APIRouter

from app.core.config import get_settings
from app.core.dependencies import ADMIN_ONLY, CurrentUser, DbSession
from app.modules.app_settings.schemas.app_setting import (
    SettingResponse,
    SettingsUpdate,
    SystemStatus,
)
from app.modules.app_settings.services.runtime_settings import SettingsService

router = APIRouter(prefix="/admin/settings", tags=["settings"], dependencies=ADMIN_ONLY)


@router.get("", response_model=list[SettingResponse])
async def list_settings(session: DbSession) -> list[dict]:
    return await SettingsService(session).list_settings()


@router.patch("", response_model=list[SettingResponse])
async def update_settings(
    data: SettingsUpdate, admin: CurrentUser, session: DbSession
) -> list[dict]:
    return await SettingsService(session).update(admin.id, data.values)


@router.get("/status", response_model=SystemStatus)
async def system_status() -> SystemStatus:
    settings = get_settings()
    return SystemStatus(
        environment=settings.app_env,
        llm_provider=settings.llm_provider,
        llm_configured=bool(settings.llm_provider and settings.llm_api_key),
        embedding_configured=bool(settings.embedding_service_url and settings.embedding_model),
        email_configured=settings.email_enabled,
        payments_configured=bool(
            settings.sslcommerz_store_id and settings.sslcommerz_store_password
        ),
        payments_mode="sandbox" if settings.sslcommerz_is_sandbox else "live",
        storage_configured=settings.cloudinary_enabled,
        frontend_url=settings.frontend_url,
    )
