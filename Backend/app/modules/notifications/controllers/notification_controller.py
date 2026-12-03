from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession
from app.core.pagination import Page, Pagination
from app.modules.notifications.models import Notification
from app.modules.notifications.schemas.notification import NotificationResponse, UnreadCount
from app.modules.notifications.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=Page[NotificationResponse])
async def list_notifications(
    user: CurrentUser,
    session: DbSession,
    params: Pagination,
    unread_only: Annotated[bool, Query()] = False,
) -> Page[NotificationResponse]:
    items, total = await NotificationService(session).list_for(user.id, params, unread_only)
    return Page[NotificationResponse].create(items, total, params)


@router.get("/unread-count", response_model=UnreadCount)
async def unread_count(user: CurrentUser, session: DbSession) -> UnreadCount:
    return UnreadCount(unread=await NotificationService(session).unread_count(user.id))


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def read_all(user: CurrentUser, session: DbSession) -> None:
    await NotificationService(session).mark_all_read(user.id)


@router.post("/{notification_id}/read", response_model=NotificationResponse)
async def read_one(notification_id: int, user: CurrentUser, session: DbSession) -> Notification:
    return await NotificationService(session).mark_read(user.id, notification_id)
