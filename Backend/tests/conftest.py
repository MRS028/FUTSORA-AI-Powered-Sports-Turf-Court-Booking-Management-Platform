import os

import pytest

# app import korar age test er environment set korte hobe
os.environ["APP_ENV"] = "testing"
os.environ["DEBUG"] = "false"
os.environ["API_V1_PREFIX"] = "/api/v1"
os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@127.0.0.1:1/slotsathi_test"
os.environ["JWT_SECRET_KEY"] = "test-only-secret-key-that-is-long-enough"


@pytest.fixture
def app():
    from app.main import create_app

    return create_app()


@pytest.fixture
async def client(app):
    from httpx import ASGITransport, AsyncClient

    # raise_app_exceptions=False lets us check the 500 response body
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client
