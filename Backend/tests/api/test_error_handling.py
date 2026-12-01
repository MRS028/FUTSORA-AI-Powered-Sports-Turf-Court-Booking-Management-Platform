import pytest

from app.core.exceptions import ConflictError, UnauthorizedError


@pytest.fixture(autouse=True)
def error_routes(app):
    """Small routes that exist only to trigger each kind of error."""

    @app.get("/test/conflict")
    async def conflict():
        raise ConflictError("Slot already booked")

    @app.get("/test/unauthorized")
    async def unauthorized():
        raise UnauthorizedError()

    @app.get("/test/crash")
    async def crash():
        raise RuntimeError("database password is hunter2")

    @app.get("/test/number/{value}")
    async def number(value: int):
        return value


async def test_app_error_uses_standard_shape(client):
    response = await client.get("/test/conflict")

    assert response.status_code == 409
    assert response.json() == {"error": {"code": "CONFLICT", "message": "Slot already booked"}}


async def test_unauthorized_sends_bearer_header(client):
    response = await client.get("/test/unauthorized")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_unknown_route_returns_404_in_same_shape(client):
    response = await client.get("/api/v1/missing")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


async def test_validation_error_does_not_echo_input(client):
    response = await client.get("/test/number/my-private-text")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "my-private-text" not in response.text


async def test_unexpected_error_hides_internal_details(client):
    response = await client.get("/test/crash")

    assert response.status_code == 500
    assert "hunter2" not in response.text
