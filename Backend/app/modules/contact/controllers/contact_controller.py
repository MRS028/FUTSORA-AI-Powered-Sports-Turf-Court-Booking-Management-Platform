from typing import Annotated

from fastapi import APIRouter, Query, Request, status

from app.core.dependencies import ADMIN_ONLY, DbSession, OptionalUser
from app.core.pagination import Page, Pagination
from app.core.rate_limit import RateLimiterDep, client_ip
from app.modules.contact.models.contact_message import ContactMessage
from app.modules.contact.schemas.contact import (
    ContactCreate,
    ContactReceived,
    ContactResponse,
    ContactStatusUpdate,
)
from app.modules.contact.services.contact_service import ContactService

# anyone may send a message
router = APIRouter(prefix="/contact", tags=["contact"])
# only admins read them
admin_router = APIRouter(prefix="/admin/messages", tags=["admin: contact"], dependencies=ADMIN_ONLY)


@router.post("", response_model=ContactReceived, status_code=status.HTTP_201_CREATED)
async def send_message(
    data: ContactCreate,
    request: Request,
    user: OptionalUser,
    limiter: RateLimiterDep,
    session: DbSession,
) -> ContactReceived:
    # a public form is a target for spam: few messages per hour from one address
    await limiter.check(f"contact:{client_ip(request)}", 5, 3600)
    await ContactService(session).submit(data, user)
    return ContactReceived(message="Thank you. Your message was sent to the team.")


@admin_router.get("", response_model=Page[ContactResponse])
async def list_messages(
    session: DbSession,
    params: Pagination,
    message_status: Annotated[str | None, Query(alias="status", pattern="^(new|handled)$")] = None,
) -> Page[ContactResponse]:
    items, total = await ContactService(session).list_messages(params, message_status)
    return Page[ContactResponse].create(items, total, params)


@admin_router.patch("/{message_id}", response_model=ContactResponse)
async def update_message(
    message_id: int, data: ContactStatusUpdate, session: DbSession
) -> ContactMessage:
    return await ContactService(session).set_status(message_id, data.status)
