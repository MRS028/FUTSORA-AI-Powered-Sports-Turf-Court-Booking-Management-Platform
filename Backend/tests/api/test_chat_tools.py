# ruff: noqa: F811  (the shop fixture is imported and then used as an argument)
"""Tool calling against the real test database. Only the LLM is fake."""

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.integrations.llm.schemas import LLMReply, ToolCall
from app.modules.bookings.models import Booking
from app.modules.chat.dependencies import get_llm_client
from app.modules.chat.models import ChatLog
from tests.api.test_bookings import FRIDAY, MONDAY, book, shop, upcoming  # noqa: F401
from tests.fake_llm import FakeLLM

CHAT = "/api/v1/chat"


@pytest.fixture
def llm(app) -> FakeLLM:
    fake = FakeLLM()
    app.dependency_overrides[get_llm_client] = lambda: fake
    return fake


def asks(*calls: tuple[str, dict]) -> LLMReply:
    return LLMReply(
        tool_calls=[
            ToolCall(name=name, arguments=arguments, id=f"call-{number}")
            for number, (name, arguments) in enumerate(calls)
        ]
    )


async def chat(api, shop, who: str = "player"):  # noqa: F811
    return await api.post(CHAT, headers=shop["headers"][who], json={"message": "question"})


def tool_results(llm) -> list[dict]:
    """What the app sent back to the model after running the tools."""
    return [item.result for item in llm.calls[1][1][-1].tool_results]


async def run_tool(api, shop, llm, name: str, arguments: dict, who: str = "player") -> dict:  # noqa: F811
    llm.replies = [asks((name, arguments)), LLMReply(text="done")]
    response = await chat(api, shop, who)
    assert response.status_code == 200
    result = tool_results(llm)[0]
    llm.calls.clear()
    return result


async def test_each_role_is_offered_only_its_own_tools(api, shop, llm):  # noqa: F811
    await chat(api, shop, "player")
    await chat(api, shop, "admin")

    player_tools = {tool.name for tool in llm.calls[0][2]}
    admin_tools = {tool.name for tool in llm.calls[1][2]}
    # nothing that books, cancels or pays: propose_booking only prepares a Confirm button
    assert player_tools == {
        "find_courts",
        "free_slots",
        "price_quote",
        "booking_status",
        "propose_booking",
        "request_login",
    }
    assert admin_tools == player_tools | {"daily_revenue"}


async def test_model_finds_a_court_and_gets_real_free_slots(api, shop, llm, session_factory):  # noqa: F811
    day = upcoming(MONDAY)
    await book(api, shop, "other", day=day, start=10, end=11)
    llm.replies = [
        asks(("find_courts", {"sport_type": "futsal"})),
        asks(("free_slots", {"court_id": shop["court_id"], "day": day.isoformat()})),
        LLMReply(text="Court A is free at 09:00."),
    ]

    response = await chat(api, shop)

    assert response.json() == {
        "answer": "Court A is free at 09:00.",
        "tools_used": ["find_courts", "free_slots"],
        "login_required": False,
        "booking_proposal": None,
    }
    courts = llm.calls[1][1][-1].tool_results[0].result["courts"]
    assert courts[0]["court_id"] == shop["court_id"]
    assert courts[0]["venue"] == "Demo Arena"
    slots = llm.calls[2][1][-1].tool_results[0].result["free_slots"]
    starts = [slot["start_at"][-5:] for slot in slots]
    assert "09:00" in starts
    assert "10:00" not in starts  # already booked
    async with session_factory() as session:
        log = (await session.scalars(select(ChatLog))).one()
    assert log.tools_used == ["find_courts", "free_slots"]


async def test_price_quote_uses_the_price_rules(api, shop, llm, session_factory):  # noqa: F811
    day = upcoming(FRIDAY).isoformat()

    result = await run_tool(
        api,
        shop,
        llm,
        "price_quote",
        {"court_id": shop["court_id"], "start_at": f"{day}T18:00", "end_at": f"{day}T20:00"},
    )

    assert result["total_bdt"] == "3000.00"
    assert result["advance_to_pay_bdt"] == "900.00"
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(Booking)) == 0


async def test_player_sees_own_booking_but_not_anyone_elses(api, shop, llm):  # noqa: F811
    mine = (await book(api, shop, "player", start=10, end=11)).json()["id"]
    theirs = (await book(api, shop, "other", start=12, end=13)).json()["id"]

    own = await run_tool(api, shop, llm, "booking_status", {"booking_id": mine})
    other = await run_tool(api, shop, llm, "booking_status", {"booking_id": theirs})
    missing = await run_tool(api, shop, llm, "booking_status", {"booking_id": 9999})
    latest = await run_tool(api, shop, llm, "booking_status", {})
    staff_view = await run_tool(api, shop, llm, "booking_status", {"booking_id": theirs}, "staff")

    assert own["bookings"][0]["status"] == "pending"
    assert own["bookings"][0]["payments"] == []
    # same answer for "not yours" and "does not exist"
    assert other == missing == {"error": "No such booking found for this user"}
    assert [item["booking_id"] for item in latest["bookings"]] == [mine]
    assert staff_view["bookings"][0]["booking_id"] == theirs
    for private in ("example.com", "01700000000", "Test User"):
        assert private not in str(staff_view)


async def test_player_cannot_get_revenue_even_if_the_model_asks(api, shop, llm):  # noqa: F811
    llm.replies = [asks(("daily_revenue", {})), LLMReply(text="Not allowed.")]

    response = await chat(api, shop, "player")

    assert tool_results(llm) == [{"error": "This tool is not available"}]
    assert response.json()["tools_used"] == []


async def test_staff_gets_the_daily_revenue(api, shop, llm):  # noqa: F811
    result = await run_tool(api, shop, llm, "daily_revenue", {}, "staff")

    assert result["revenue"]["net"] == "0.00"


@pytest.mark.parametrize(
    "name, arguments, error",
    [
        ("delete_booking", {"booking_id": 1}, "This tool is not available"),
        ("free_slots", {"court_id": "abc", "day": "kal"}, "Invalid arguments"),
        ("free_slots", {"court_id": 999, "day": "2030-01-01"}, "Court not found"),
    ],
)
async def test_bad_tool_requests_are_reported_to_the_model(api, shop, llm, name, arguments, error):  # noqa: F811
    result = await run_tool(api, shop, llm, name, arguments)

    assert result["error"] == error


async def test_tool_loop_stops_at_the_limit(api, shop, llm):  # noqa: F811
    llm.replies = [asks(("find_courts", {})) for _ in range(10)]

    response = await chat(api, shop)

    assert len(llm.calls) == get_settings().chat_max_tool_rounds + 1
    assert response.json()["answer"].startswith("Sorry")
    assert response.json()["tools_used"] == ["find_courts"]


async def test_only_a_few_tool_calls_run_at_once(api, shop, llm):  # noqa: F811
    llm.replies = [asks(*[("find_courts", {})] * 7), LLMReply(text="done")]

    await chat(api, shop)

    results = tool_results(llm)
    assert len(results) == 7  # every call still gets an answer
    assert [("error" in item) for item in results] == [False] * 5 + [True] * 2


# ---- guests and booking by chat ----


async def test_guest_gets_public_tools_and_login_required_for_private_ones(api, shop, llm):  # noqa: F811
    day = upcoming(MONDAY)
    llm.replies = [
        asks(
            ("find_courts", {}),
            ("booking_status", {}),
            (
                "propose_booking",
                {
                    "court_id": shop["court_id"],
                    "start_at": f"{day}T10:00",
                    "end_at": f"{day}T11:00",
                },
            ),
        ),
        LLMReply(text="Please sign in to book."),
    ]

    response = await api.post(CHAT, json={"message": "book court A at 10"})

    body = response.json()
    assert body["login_required"] is True
    assert body["booking_proposal"] is None
    results = tool_results(llm)
    assert "courts" in results[0]
    assert results[1]["error"] == "login_required"
    assert results[2]["error"] == "login_required"
    assert "courts" not in results[1]


async def test_guest_still_cannot_use_staff_tools(api, shop, llm):  # noqa: F811
    llm.replies = [asks(("daily_revenue", {})), LLMReply(text="no")]

    await api.post(CHAT, json={"message": "revenue?"})

    assert tool_results(llm)[0] == {"error": "This tool is not available"}


async def test_signed_in_user_gets_a_proposal_and_nothing_is_booked(
    api, shop, llm, session_factory
):  # noqa: F811
    day = upcoming(MONDAY)
    llm.replies = [
        asks(
            (
                "propose_booking",
                {
                    "court_id": shop["court_id"],
                    "start_at": f"{day}T10:00",
                    "end_at": f"{day}T11:00",
                },
            )
        ),
        LLMReply(text="Please check and confirm."),
    ]

    response = await chat(api, shop)

    proposal = response.json()["booking_proposal"]
    assert proposal["court_id"] == shop["court_id"]
    assert proposal["start_at"] == f"{day}T10:00"
    assert proposal["total_bdt"] and proposal["advance_to_pay_bdt"]
    assert response.json()["login_required"] is False
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(Booking)) == 0


async def test_proposal_for_a_taken_slot_is_an_error_not_a_proposal(api, shop, llm):  # noqa: F811
    day = upcoming(MONDAY)
    await book(api, shop, "other", day=day, start=10, end=11)
    llm.replies = [
        asks(
            (
                "propose_booking",
                {
                    "court_id": shop["court_id"],
                    "start_at": f"{day}T10:00",
                    "end_at": f"{day}T11:00",
                },
            )
        ),
        LLMReply(text="That slot is taken."),
    ]

    response = await chat(api, shop)

    assert response.json()["booking_proposal"] is None
    assert "error" in tool_results(llm)[0]


async def test_request_login_tool_shows_the_sign_in_button_to_guests_only(api, shop, llm):
    llm.replies = [asks(("request_login", {})), LLMReply(text="Please sign in.")]
    guest = await api.post(CHAT, json={"message": "I want to book"})

    llm.replies = [asks(("request_login", {})), LLMReply(text="You are signed in.")]
    member = await chat(api, shop)

    assert guest.json()["login_required"] is True
    assert member.json()["login_required"] is False
