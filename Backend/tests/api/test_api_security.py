# ruff: noqa: F811  (pytest fixtures are imported and then used as arguments)
"""Security checks across the whole API: who may call what, abuse limits, safe responses."""

import logging
import re
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from app.core.config import get_settings
from app.core.security_headers import SecurityHeadersMiddleware
from app.integrations.llm.schemas import LLMReply
from app.modules.chat.dependencies import get_llm_client
from tests.api.test_bookings import MONDAY, book, shop, upcoming  # noqa: F401
from tests.conftest import TEST_PASSWORD, token_in_mail
from tests.fake_llm import FakeLLM

LOGIN = "/api/v1/auth/login"
REGISTER = "/api/v1/auth/register"
ME = "/api/v1/auth/me"
CHAT = "/api/v1/chat"

# Routes that need no login. A new public route must be added here on purpose.
PUBLIC_ROUTES = {
    "GET health",
    "GET health/ready",
    "POST auth/register",
    "POST auth/login",
    "POST auth/verify-email",
    "POST auth/resend-verification",
    "GET venues",
    "GET venues/{venue_id}",
    "GET venues/{venue_id}/policy",
    "GET courts",
    "GET courts/{court_id}",
    "GET courts/{court_id}/price-rules",
    "GET courts/{court_id}/slots",
    # called by the gateway; the server checks the payment itself with SSLCommerz
    "POST payments/sslcommerz/success",
    "POST payments/sslcommerz/fail",
    "POST payments/sslcommerz/cancel",
    "POST payments/sslcommerz/ipn",
}

# What a player may reach (the rest of the secured routes must answer 403).
PLAYER_ROUTES = {
    "GET auth/me",
    "PATCH auth/me",
    "POST auth/change-password",
    "POST uploads/avatar",
    "GET memberships/me",
    "POST bookings/quote",
    "POST bookings",
    "GET bookings",
    "GET bookings/{booking_id}",
    "GET bookings/{booking_id}/invoice",
    "GET notifications",
    "GET notifications/unread-count",
    "POST notifications/read-all",
    "POST notifications/{notification_id}/read",
    "POST bookings/{booking_id}/cancel",
    "POST payments/initialize",
    "GET payments/history",
    "GET payments/{payment_id}",
    "POST payments/{payment_id}/sync",
    "GET bookings/{booking_id}/payments",
    "GET payments/{payment_id}/refunds",
    "GET my-refunds",
    "GET my-refunds/summary",
    "POST chat",
    "POST contact",
}
# staff add these. Everything else is admin only.
STAFF_ROUTES = PLAYER_ROUTES | {
    "GET customers",
    "GET reports/daily",
    "PATCH bookings/{booking_id}/status",
    "POST bookings/{booking_id}/payments",
}


# open to guests, but they behave differently for a logged in user (tested in test_chat.py)
OPTIONAL_LOGIN_ROUTES = {"POST chat", "POST contact"}


def routes_of(app) -> tuple[set[str], set[str]]:
    """(public, secured) routes read from the OpenAPI document, as 'METHOD path'."""
    public, secured = set(), set()
    for path, operations in app.openapi()["paths"].items():
        for method, operation in operations.items():
            name = f"{method.upper()} {path.removeprefix('/api/v1/')}"
            if name in OPTIONAL_LOGIN_ROUTES:
                continue
            (secured if operation.get("security") else public).add(name)
    return public, secured


async def call(api, route: str, headers: dict | None = None):
    method, path = route.split(" ", 1)
    url = "/api/v1/" + re.sub(r"\{[a-z_]+\}", "999999", path)
    body = {} if method in ("POST", "PUT", "PATCH") else None
    return await api.request(method, url, headers=headers, json=body)


# ---- who may call what ----


def test_public_routes_are_exactly_the_expected_ones(app):
    public, _ = routes_of(app)

    assert public == PUBLIC_ROUTES


async def test_every_protected_route_needs_a_login(api, app):
    _, secured = routes_of(app)

    for route in sorted(secured):
        response = await call(api, route)
        assert response.status_code == 401, route
        assert response.json()["error"]["code"] == "UNAUTHORIZED", route


async def test_roles_reach_only_their_own_routes(api, app, shop):
    _, secured = routes_of(app)
    allowed = {"player": PLAYER_ROUTES, "staff": STAFF_ROUTES, "admin": secured}

    for role, routes in allowed.items():
        for route in sorted(secured):
            response = await call(api, route, shop["headers"][role])
            if route in routes:
                assert response.status_code not in (401, 403), (role, route)
            else:
                assert response.status_code == 403, (role, route)


# ---- tokens ----


def forged(payload: dict, key: str, algorithm: str) -> str:
    return jwt.encode(payload, key, algorithm=algorithm)


@pytest.mark.filterwarnings("ignore:The HMAC key is")  # short test key on purpose
@pytest.mark.parametrize(
    "case", ["none", "other_key", "no_expiry", "text_subject", "wrong_algorithm"]
)
async def test_forged_tokens_are_rejected(api, shop, case):
    now = datetime.now(UTC)
    payload = {"sub": str(shop["users"]["admin"].id), "iat": now, "exp": now + timedelta(hours=1)}
    secret = get_settings().jwt_secret_key.get_secret_value()
    token = {
        # an unsigned token that claims to be the admin
        "none": forged(payload, "", "none")
        if False
        else jwt.encode(payload, None, algorithm="none"),
        "other_key": forged(payload, "x" * 40, "HS256"),
        "no_expiry": forged({"sub": payload["sub"], "iat": now}, secret, "HS256"),
        "text_subject": forged({**payload, "sub": "admin"}, secret, "HS256"),
        # signed with the right key but another algorithm than the server accepts
        "wrong_algorithm": forged(payload, secret, "HS512"),
    }[case]

    response = await api.get(ME, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


async def test_the_role_in_a_token_is_never_used(api, shop):
    now = datetime.now(UTC)
    secret = get_settings().jwt_secret_key.get_secret_value()
    payload = {
        "sub": str(shop["users"]["player"].id),
        "iat": now,
        "exp": now + timedelta(hours=1),
        "role": "admin",
    }
    token = forged(payload, secret, "HS256")

    response = await api.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403


# ---- abuse limits ----


async def test_login_is_limited_per_ip_and_email(api, create_user, monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_login", 3)
    await create_user("victim@example.com")
    guess = {"email": "victim@example.com", "password": "wrong-password-1"}

    codes = [(await api.post(LOGIN, json=guess)).status_code for _ in range(3)]
    blocked = await api.post(LOGIN, json=guess)
    # even the right password waits: otherwise the limit would not stop a guessing script
    right = await api.post(LOGIN, json={**guess, "password": TEST_PASSWORD})
    other_email = await api.post(LOGIN, json={**guess, "email": "someone@example.com"})

    assert codes == [401, 401, 401]
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
    assert int(blocked.headers["Retry-After"]) > 0
    assert right.status_code == 429
    assert other_email.status_code == 401


async def test_registration_is_limited_per_ip(api, monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_register", 2)

    def new_user(number: int) -> dict:
        return {
            "name": "Spam Bot",
            "email": f"bot{number}@example.com",
            "phone": "01700000000",
            "password": "test-password-123",
        }

    codes = [(await api.post(REGISTER, json=new_user(n))).status_code for n in range(3)]

    assert codes == [201, 201, 429]


async def test_chat_is_limited_per_user_before_the_llm_is_called(api, app, shop, monkeypatch):
    llm = FakeLLM()
    app.dependency_overrides[get_llm_client] = lambda: llm
    llm.replies = [LLMReply(text="ok")] * 5
    monkeypatch.setattr(get_settings(), "rate_limit_chat", 2)
    player, other = shop["headers"]["player"], shop["headers"]["other"]

    codes = [
        (await api.post(CHAT, headers=player, json={"message": "hi"})).status_code for _ in range(3)
    ]
    another_user = await api.post(CHAT, headers=other, json={"message": "hi"})

    assert codes == [200, 200, 429]
    assert another_user.status_code == 200
    assert len(llm.calls) == 3  # the blocked request never reached the model


async def test_a_player_cannot_hold_unlimited_slots(api, shop, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_pending_bookings", 2)

    first = await book(api, shop, "player", start=8, end=9)
    await book(api, shop, "player", start=9, end=10)
    third = await book(api, shop, "player", start=10, end=11)
    other_user = await book(api, shop, "other", start=10, end=11)
    staff = await book(api, shop, "staff", start=11, end=12)

    assert third.status_code == 422
    assert third.json()["error"]["code"] == "BUSINESS_RULE_VIOLATION"
    assert other_user.status_code == 201  # the limit is per player
    assert staff.status_code == 201  # walk-in bookings by staff hold nothing

    # cancelling a hold makes room again
    await api.post(
        f"/api/v1/bookings/{first.json()['id']}/cancel", headers=shop["headers"]["player"]
    )
    assert (
        await book(api, shop, "player", start=10, end=11)
    ).status_code == 409  # taken by "other"
    assert (await book(api, shop, "player", start=12, end=13)).status_code == 201


# ---- input handling ----


async def test_client_cannot_set_booking_price_status_or_owner(api, shop):
    day = upcoming(MONDAY)
    base = {
        "court_id": shop["court_id"],
        "start_at": f"{day}T10:00:00+06:00",
        "end_at": f"{day}T11:00:00+06:00",
    }
    player = shop["headers"]["player"]

    for extra in ({"total_price": "1"}, {"status": "confirmed"}, {"advance_paid": "1000"}):
        response = await api.post("/api/v1/bookings", headers=player, json={**base, **extra})
        assert response.status_code == 422, extra

    someone_else = {"user_id": shop["users"]["other"].id}
    response = await api.post("/api/v1/bookings", headers=player, json={**base, **someone_else})
    assert response.status_code == 403

    listed = await api.get("/api/v1/bookings", headers=shop["headers"]["admin"])
    assert listed.json()["total"] == 0


INJECTIONS = ["' OR '1'='1", "'; DROP TABLE users; --", "%' OR 1=1 --", "\\", "\x00"]


@pytest.mark.parametrize("payload", INJECTIONS)
async def test_injection_text_in_filters_is_plain_data(api, shop, payload):
    for url, name in (
        ("/api/v1/venues", "search"),
        ("/api/v1/venues", "area"),
        ("/api/v1/courts", "search"),
        ("/api/v1/customers", "search"),
    ):
        response = await api.get(url, headers=shop["headers"]["staff"], params={name: payload})
        assert response.status_code in (200, 422), (url, name)
        if response.status_code == 200:
            assert response.json()["total"] == 0, (url, name)

    # the tables still exist and the data is intact
    assert (await api.get("/api/v1/venues")).json()["total"] == 1


@pytest.mark.parametrize("value", ["1 OR 1=1", "1;DROP TABLE users", "-1", "99999999999999999999"])
async def test_injection_text_in_a_path_id_is_rejected(api, shop, value):
    response = await api.get(f"/api/v1/venues/{value}")

    assert response.status_code in (404, 422)


async def test_page_size_is_capped(api):
    response = await api.get("/api/v1/venues?size=100000")

    assert response.status_code == 422


# ---- responses and logs ----


async def test_responses_carry_security_headers(api):
    for url in ("/api/v1/health", "/api/v1/auth/me", "/api/v1/nothing-here"):
        response = await api.get(url)
        assert response.headers["X-Content-Type-Options"] == "nosniff", url
        assert response.headers["X-Frame-Options"] == "DENY", url
        assert response.headers["Cache-Control"] == "no-store", url
        assert "Strict-Transport-Security" not in response.headers


def test_hsts_is_sent_only_when_asked_for():
    def build(hsts: bool) -> TestClient:
        app = Starlette(routes=[Route("/", lambda request: PlainTextResponse("ok"))])
        app.add_middleware(SecurityHeadersMiddleware, hsts=hsts)
        return TestClient(app)

    assert "Strict-Transport-Security" in build(True).get("/").headers
    assert "Strict-Transport-Security" not in build(False).get("/").headers


def test_api_docs_are_hidden_in_production(monkeypatch):
    from fastapi.testclient import TestClient as AppClient

    from app.main import create_app

    monkeypatch.setattr(get_settings(), "app_env", "production")
    client = AppClient(create_app())

    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_cors_allows_only_the_configured_frontend(monkeypatch):
    from fastapi.testclient import TestClient as AppClient

    from app.main import create_app

    monkeypatch.setattr(get_settings(), "frontend_url", "https://futsora.example")
    client = AppClient(create_app())
    ask = {"Access-Control-Request-Method": "GET"}

    good = client.options("/api/v1/venues", headers={"Origin": "https://futsora.example", **ask})
    evil = client.options("/api/v1/venues", headers={"Origin": "https://evil.example", **ask})

    assert good.headers.get("access-control-allow-origin") == "https://futsora.example"
    assert "access-control-allow-origin" not in evil.headers


async def test_passwords_and_tokens_never_reach_the_logs(api, create_user, caplog, outbox):
    caplog.set_level(logging.DEBUG)
    password = "very-secret-pass-987"
    await api.post(
        REGISTER,
        json={
            "name": "Log Test",
            "email": "log@example.com",
            "phone": "01700000000",
            "password": password,
        },
    )
    await api.post("/api/v1/auth/verify-email", json={"token": token_in_mail(outbox[-1])})
    login = await api.post(LOGIN, json={"email": "log@example.com", "password": password})
    token = login.json()["access_token"]
    await api.get(ME, headers={"Authorization": f"Bearer {token}"})
    await api.post(LOGIN, json={"email": "log@example.com", "password": "wrong-guess-1234"})

    logged = " ".join(record.getMessage() for record in caplog.records)
    assert password not in logged
    assert token not in logged
    assert "wrong-guess-1234" not in logged
