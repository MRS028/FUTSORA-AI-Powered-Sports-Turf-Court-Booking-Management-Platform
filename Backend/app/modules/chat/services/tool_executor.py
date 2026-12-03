"""The list of tools and the one place that runs them.

The model only asks for a tool. This code decides whether the current user may use it,
checks the arguments and runs it.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ForbiddenError, NotFoundError
from app.integrations.embeddings.client import EmbeddingClient
from app.integrations.llm.schemas import ToolCall, ToolSpec
from app.modules.bookings.services.booking_service import is_staff
from app.modules.chat.schemas import tools as args
from app.modules.chat.services import booking_tools, knowledge_tool
from app.modules.courts.models import SportType
from app.modules.users.models import User


@dataclass(frozen=True)
class Tool:
    spec: ToolSpec
    arguments: type[BaseModel]
    run: Callable[..., Awaitable[dict]]
    staff_only: bool = False
    needs_login: bool = False  # guests may call it, but only get 'login required' back
    needs_embedder: bool = False  # RAG tool chalate embedding service lage


def _spec(name: str, description: str, properties: dict, required: tuple = ()) -> ToolSpec:
    # schema hate likhechi, karon Gemini sob JSON schema keyword ney na
    parameters = {"type": "object", "properties": properties, "required": list(required)}
    return ToolSpec(name=name, description=description, parameters=parameters)


COURT_ID = {"type": "integer", "description": "court_id from find_courts"}
DAY = {"type": "string", "description": "date as YYYY-MM-DD"}
DATE_TIME = {"type": "string", "description": "venue local time as YYYY-MM-DDTHH:MM"}

TOOLS = {
    tool.spec.name: tool
    for tool in (
        Tool(
            _spec(
                "find_courts",
                "List the active venues and courts with court_id, sport, opening hours and "
                "base price. Call this first to get a court_id.",
                {"sport_type": {"type": "string", "enum": [item.value for item in SportType]}},
            ),
            args.FindCourtsArgs,
            booking_tools.find_courts,
        ),
        Tool(
            _spec(
                "free_slots",
                "Free time slots of one court on one day, with the price of each slot. A "
                "time that is not in the list is not free.",
                {"court_id": COURT_ID, "day": DAY},
                ("court_id", "day"),
            ),
            args.FreeSlotsArgs,
            booking_tools.free_slots,
        ),
        Tool(
            _spec(
                "price_quote",
                "Total price and advance for booking a court for a time range, including the "
                "current user's membership discount. This does not create a booking.",
                {"court_id": COURT_ID, "start_at": DATE_TIME, "end_at": DATE_TIME},
                ("court_id", "start_at", "end_at"),
            ),
            args.PriceQuoteArgs,
            booking_tools.price_quote,
        ),
        Tool(
            _spec(
                "request_login",
                "Call this when a guest (not signed in) wants to book or see their own bookings. "
                "It shows a Sign in button under your answer.",
                {},
            ),
            args.RequestLoginArgs,
            booking_tools.request_login,
        ),
        Tool(
            _spec(
                "propose_booking",
                "Prepare a booking for the user to confirm: it checks the slots and gives the "
                "price. This does NOT book anything. Use it when the user wants to book, after "
                "you know the court, the start and the end. A Confirm button appears for the "
                "user; never say that the booking is done.",
                {"court_id": COURT_ID, "start_at": DATE_TIME, "end_at": DATE_TIME},
                ("court_id", "start_at", "end_at"),
            ),
            args.ProposeBookingArgs,
            booking_tools.propose_booking,
            needs_login=True,
        ),
        Tool(
            _spec(
                "booking_status",
                "Status and payments of the current user's bookings. Call it without "
                "booking_id to get the latest bookings; do not ask the user for an id first.",
                {"booking_id": {"type": "integer"}},
            ),
            args.BookingStatusArgs,
            booking_tools.booking_status,
            needs_login=True,
        ),
        Tool(
            _spec(
                "search_knowledge",
                "Search the venue rules and FAQ documents: booking, advance payment, "
                "cancellation, refunds, safety, parking and facilities, memberships. "
                "Write the query in the language of the question.",
                {"query": {"type": "string", "description": "what the user wants to know"}},
                ("query",),
            ),
            args.SearchKnowledgeArgs,
            knowledge_tool.search_knowledge,
            needs_embedder=True,
        ),
        Tool(
            _spec(
                "daily_revenue",
                "Bookings, money received, refunds and payment methods of one day. Without "
                "day it uses today.",
                {"day": DAY},
            ),
            args.DailyRevenueArgs,
            booking_tools.daily_revenue,
            staff_only=True,
        ),
    )
}


class ToolExecutor:
    def __init__(
        self, session: AsyncSession, user: User | None, embedder: EmbeddingClient | None = None
    ) -> None:
        self.session = session
        self.user = user  # None for a guest
        self.embedder = embedder
        self.used: list[str] = []
        self.login_required = False
        self.proposal: dict | None = None

    def _allowed(self, tool: Tool) -> bool:
        if tool.needs_embedder and self.embedder is None:
            return False  # knowledge base set kora nai
        return not tool.staff_only or (self.user is not None and is_staff(self.user))

    def specs(self) -> list[ToolSpec]:
        # player ke staff er tool dekhaoi hoy na
        return [tool.spec for tool in TOOLS.values() if self._allowed(tool)]

    async def execute(self, call: ToolCall) -> dict:
        """Always returns a dict for the model. Errors are told to it, not raised."""
        tool = TOOLS.get(call.name)
        # dekhano na holeo model naam bole dite pare, tai ekhaneo role check
        if tool is None or not self._allowed(tool):
            return {"error": "This tool is not available"}

        if tool.needs_login and self.user is None:
            # the server decides, whatever the model says: no login, no booking data
            self.login_required = True
            return {"error": "login_required", "message": "The user must sign in first."}

        try:
            arguments = tool.arguments.model_validate(call.arguments)
        except ValidationError as error:
            fields = sorted({str(item["loc"][0]) for item in error.errors() if item["loc"]})
            return {"error": "Invalid arguments", "fields": fields}

        try:
            if tool.needs_embedder:
                result = await tool.run(self.session, self.user, arguments, self.embedder)
            else:
                result = await tool.run(self.session, self.user, arguments)
        except (ForbiddenError, NotFoundError) as error:
            # onno karo booking ache kina setao bola jabe na
            if call.name == "booking_status":
                result = {"error": "No such booking found for this user"}
            else:
                result = {"error": error.message}
        except AppError as error:
            result = {"error": error.message}

        if call.name == "request_login" and self.user is None:
            self.login_required = True
        if call.name == "propose_booking" and "proposal" in result:
            self.proposal = result["proposal"]  # the controller sends it to the Confirm button
        self.used.append(call.name)
        return result
