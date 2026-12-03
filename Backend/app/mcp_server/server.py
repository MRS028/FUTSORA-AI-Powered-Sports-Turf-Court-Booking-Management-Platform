"""The MCP server: 3 tools, 1 resource and 1 prompt.

It calls the same functions and services as the chat assistant and the REST API, so a price
or a free slot is always the same everywhere. All tools are read-only.
"""

import json
from collections.abc import Awaitable, Callable
from typing import Any

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.database import get_session_factory
from app.core.exceptions import AppError
from app.core.pagination import PageParams
from app.mcp_server.auth import authenticate, require_staff
from app.modules.chat.schemas.tools import (
    DailyRevenueArgs,
    FindCourtsArgs,
    FreeSlotsArgs,
    PriceQuoteArgs,
)
from app.modules.chat.services import booking_tools
from app.modules.users.models import User
from app.modules.venues.services.venue_service import VenueService

SessionFactory = async_sessionmaker[AsyncSession]
Handler = Callable[[AsyncSession, User | None, Any], Awaitable[dict]]

INSTRUCTIONS = (
    "FUTSORA books futsal, cricket and badminton courts. Use find_free_slots and "
    "get_price_quote for availability and prices. daily_report needs a staff or admin token. "
    "Nothing here creates or changes a booking."
)

DAILY_BRIEF = """You are preparing the daily operations brief of FUTSORA for the staff.
Date: {day}.

1. Call the daily_report tool for this date.
2. Write a short brief with: bookings by status, money received, refunds and net revenue,
   and payments by method.
3. Point out anything unusual, for example many cancellations or no shows.
4. Use only the numbers returned by the tool. If a number is missing, say so.
Money is in BDT."""


def build_mcp_server(session_factory: SessionFactory | None = None) -> MCPServer:
    factory = session_factory or get_session_factory()
    mcp = MCPServer("futsora", instructions=INSTRUCTIONS)

    async def run(
        ctx: Context,
        handler: Handler,
        arguments: type[BaseModel],
        data: dict[str, Any],
        staff_only: bool = False,
    ) -> dict:
        """Check the caller and the arguments, then run the shared tool function."""
        async with factory() as session:
            user = await authenticate(ctx, session)
            if staff_only:
                user = require_staff(user)
            try:
                return await handler(session, user, arguments.model_validate(data))
            except ValidationError as error:
                fields = sorted({str(item["loc"][0]) for item in error.errors() if item["loc"]})
                raise ToolError(f"Invalid arguments: {', '.join(fields)}") from None
            except AppError as error:
                raise ToolError(error.message) from None

    @mcp.tool()
    async def find_free_slots(court_id: int, day: str, ctx: Context) -> dict:
        """Free time slots of one court on one day (YYYY-MM-DD), with the price of each slot.

        Get court_id from the futsora://venues resource.
        """
        return await run(
            ctx, booking_tools.free_slots, FreeSlotsArgs, {"court_id": court_id, "day": day}
        )

    @mcp.tool()
    async def get_price_quote(court_id: int, start_at: str, end_at: str, ctx: Context) -> dict:
        """Price and advance for a court and a time range. Times are venue local time, as
        YYYY-MM-DDTHH:MM. A logged in caller also gets their membership discount.
        """
        data = {"court_id": court_id, "start_at": start_at, "end_at": end_at}
        return await run(ctx, booking_tools.price_quote, PriceQuoteArgs, data)

    @mcp.tool()
    async def daily_report(ctx: Context, day: str | None = None) -> dict:
        """Bookings, revenue, refunds and payment methods of one day (default today).

        Staff and admin only: send the access token as `Authorization: Bearer <token>`.
        """
        return await run(
            ctx, booking_tools.daily_revenue, DailyRevenueArgs, {"day": day}, staff_only=True
        )

    @mcp.resource(
        "futsora://venues",
        name="venues",
        description="Active venues with their courts and opening hours",
        mime_type="application/json",
    )
    async def venues() -> str:
        async with factory() as session:
            found, _ = await VenueService(session).list_venues(
                PageParams(page=1, size=100), search=None, area=None, is_active=True
            )
            courts = (await booking_tools.find_courts(session, None, FindCourtsArgs()))["courts"]
        by_venue: dict[str, list[dict]] = {}
        for court in courts:
            by_venue.setdefault(court["venue"], []).append(
                {key: court[key] for key in ("court_id", "court", "sport", "capacity")}
                | {"base_price_per_slot_bdt": court["base_price_per_slot_bdt"]}
            )
        items = [
            {
                "name": venue.name,
                "area": venue.area,
                "address": venue.address,
                "open": venue.open_time.strftime("%H:%M"),
                "close": venue.close_time.strftime("%H:%M"),
                "open_24_hours": venue.open_24_hours,
                "courts": by_venue.get(venue.name, []),
            }
            for venue in found
        ]
        return json.dumps({"venues": items}, ensure_ascii=False)

    @mcp.prompt()
    def daily_ops_brief(day: str = "today") -> str:
        """Ask the model to write the daily operations brief for the staff."""
        return DAILY_BRIEF.format(day=day)

    return mcp
