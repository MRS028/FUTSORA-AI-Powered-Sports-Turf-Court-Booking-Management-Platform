# ruff: noqa: F811  (pytest fixtures are imported and then used as arguments)
"""The MCP server, called with the official MCP client. Only the database is the test one."""

import json
from contextlib import asynccontextmanager

import httpx2
import pytest
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from pydantic import SecretStr

from app.core.config import get_settings
from app.core.security import create_access_token
from app.mcp_server.server import build_mcp_server
from tests.api.test_bookings import FRIDAY, MONDAY, book, shop, upcoming  # noqa: F401

QUOTE = "/api/v1/bookings/quote"


def text_of(result) -> str:
    return " ".join(block.text for block in result.content)


def data_of(result) -> dict:
    return json.loads(text_of(result))


@asynccontextmanager
async def http_client(session_factory, token: str | None = None, header: str | None = None):
    """The server over real HTTP semantics, the way /mcp is served."""
    app = build_mcp_server(session_factory).streamable_http_app(streamable_http_path="/mcp")
    headers = {}
    if header:
        headers["Authorization"] = header
    elif token:
        headers["Authorization"] = f"Bearer {token}"
    async with app.router.lifespan_context(app):
        transport = httpx2.ASGITransport(app=app)
        async with httpx2.AsyncClient(
            transport=transport, base_url="http://localhost:8000", headers=headers
        ) as http:
            yield Client(streamable_http_client("http://localhost:8000/mcp", http_client=http))


async def test_server_offers_three_read_only_tools_a_resource_and_a_prompt(session_factory):
    async with Client(build_mcp_server(session_factory)) as client:
        tools = await client.list_tools()
        resources = await client.list_resources()
        prompts = await client.list_prompts()

    assert {tool.name for tool in tools.tools} == {
        "find_free_slots",
        "get_price_quote",
        "daily_report",
    }
    assert [str(item.uri) for item in resources.resources] == ["futsora://venues"]
    assert [prompt.name for prompt in prompts.prompts] == ["daily_ops_brief"]


async def test_free_slots_leave_out_a_booked_slot(api, shop, session_factory):
    day = upcoming(MONDAY)
    await book(api, shop, "player", day=day, start=10, end=11)

    async with Client(build_mcp_server(session_factory)) as client:
        result = await client.call_tool(
            "find_free_slots", {"court_id": shop["court_id"], "day": day.isoformat()}
        )

    starts = [slot["start_at"][-5:] for slot in data_of(result)["free_slots"]]
    assert "09:00" in starts
    assert "10:00" not in starts


async def test_price_quote_is_the_same_as_the_rest_api(api, shop, session_factory):
    day = upcoming(FRIDAY)
    rest = await api.post(
        QUOTE,
        headers=shop["headers"]["player"],
        json={
            "court_id": shop["court_id"],
            "start_at": f"{day}T18:00:00+06:00",
            "end_at": f"{day}T20:00:00+06:00",
        },
    )

    async with Client(build_mcp_server(session_factory)) as client:
        result = await client.call_tool(
            "get_price_quote",
            {"court_id": shop["court_id"], "start_at": f"{day}T18:00", "end_at": f"{day}T20:00"},
        )

    quote = data_of(result)
    assert quote["total_bdt"] == rest.json()["total_price"] == "3000.00"
    assert quote["advance_to_pay_bdt"] == rest.json()["advance_amount"]


async def test_venues_resource_lists_courts_with_their_ids(shop, session_factory):
    async with Client(build_mcp_server(session_factory)) as client:
        resource = await client.read_resource("futsora://venues")

    venue = json.loads(resource.contents[0].text)["venues"][0]
    assert venue["name"] == "Demo Arena"
    assert venue["courts"][0]["court_id"] == shop["court_id"]


async def test_daily_ops_brief_prompt_asks_for_the_daily_report(session_factory):
    async with Client(build_mcp_server(session_factory)) as client:
        prompt = await client.get_prompt("daily_ops_brief", {"day": "2030-01-05"})

    message = prompt.messages[0].content.text
    assert "daily_report" in message
    assert "2030-01-05" in message


@pytest.mark.parametrize(
    "tool, arguments, message",
    [
        ("find_free_slots", {"court_id": 1, "day": "tomorrow"}, "Invalid arguments: day"),
        ("find_free_slots", {"court_id": 999, "day": "2030-01-01"}, "Court not found"),
        ("get_price_quote", {"court_id": 1, "start_at": "x", "end_at": "y"}, "Invalid arguments"),
    ],
)
async def test_bad_calls_return_a_short_error(shop, session_factory, tool, arguments, message):
    async with Client(build_mcp_server(session_factory)) as client:
        result = await client.call_tool(tool, arguments)

    assert result.is_error
    assert message in text_of(result)
    assert "Traceback" not in text_of(result)


async def test_daily_report_needs_a_staff_or_admin_token_over_http(shop, session_factory):
    users = shop["users"]
    expected = {
        None: "Login required",
        create_access_token(users["player"].id): "Only staff and admin",
    }
    for token, message in expected.items():
        async with http_client(session_factory, token) as client, client:
            result = await client.call_tool("daily_report", {})
        assert result.is_error
        assert message in text_of(result)

    for role in ("staff", "admin"):
        token = create_access_token(users[role].id)
        async with http_client(session_factory, token) as client, client:
            result = await client.call_tool("daily_report", {})
        assert not result.is_error
        assert data_of(result)["revenue"]["net"] == "0.00"


@pytest.mark.parametrize("header", ["Bearer not-a-jwt", "Basic abc", "Bearer "])
async def test_a_wrong_token_is_refused_even_for_public_tools(shop, session_factory, header):
    async with http_client(session_factory, header=header) as client, client:
        result = await client.call_tool(
            "find_free_slots", {"court_id": shop["court_id"], "day": "2030-01-01"}
        )

    assert result.is_error


async def test_a_token_of_a_deactivated_user_is_refused(shop, session_factory):
    from sqlalchemy import update

    from app.modules.users.models import User

    staff = shop["users"]["staff"]
    async with session_factory() as session:
        await session.execute(update(User).where(User.id == staff.id).values(is_active=False))
        await session.commit()

    async with http_client(session_factory, create_access_token(staff.id)) as client, client:
        result = await client.call_tool("daily_report", {})

    assert result.is_error
    assert "not available" in text_of(result)


async def test_stdio_style_caller_uses_the_token_from_the_settings(
    shop,
    session_factory,
    monkeypatch,
):
    # no HTTP headers here, like the stdio server
    async with Client(build_mcp_server(session_factory)) as client:
        refused = await client.call_tool("daily_report", {})
        token = create_access_token(shop["users"]["admin"].id)
        monkeypatch.setattr(get_settings(), "mcp_access_token", SecretStr(token))
        allowed = await client.call_tool("daily_report", {})

    assert refused.is_error
    assert not allowed.is_error


def test_the_main_app_serves_mcp_at_the_root_path_without_a_redirect(app):
    paths = [getattr(route, "path", None) for route in app.routes]

    assert "/mcp" in paths
    assert "/mcp/" not in paths
