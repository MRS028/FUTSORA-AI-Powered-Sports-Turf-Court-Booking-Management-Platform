import os
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from httpx import ASGITransport, AsyncClient
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import ENV_FILE
from app.core.database import get_db_session
from app.core.security import create_access_token, hash_password
from app.models import Base
from app.modules.users.models import User, UserRole

# settings first use hoy create_app() e, tar age test er environment set kora lage
os.environ["APP_ENV"] = "testing"
os.environ["DEBUG"] = "false"
os.environ["API_V1_PREFIX"] = "/api/v1"
os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@127.0.0.1:1/futsora_test"
os.environ["JWT_SECRET_KEY"] = "test-only-secret-key-that-is-long-enough"
# fake mail settings, so a test never uses the real SMTP account from .env
os.environ["SMTP_HOST"] = "smtp.test.invalid"
os.environ["SMTP_USER"] = "test@example.com"
os.environ["SMTP_PASS"] = "test-only-password"
os.environ["EMAIL_FROM"] = "test@example.com"
# most test venues use 60 minute slots; the real app allows only 90
os.environ["ALLOWED_SLOT_MINUTES"] = "[60, 90]"
os.environ["CLOUDINARY_CLOUD_NAME"] = "testcloud"
os.environ["CLOUDINARY_API_KEY"] = "test-key"
os.environ["CLOUDINARY_API_SECRET"] = "test-secret"

BACKEND_DIR = Path(__file__).resolve().parents[1]
TEST_PASSWORD = "test-password-123"


@pytest.fixture(autouse=True)
def outbox(monkeypatch) -> list:
    """Every email a test sends lands here instead of going to a mail server."""
    sent: list = []
    monkeypatch.setattr(
        "app.integrations.email.mailer.deliver", lambda settings, message: sent.append(message)
    )
    return sent


@pytest.fixture
def app(monkeypatch):
    from app.core.config import get_settings
    from app.main import create_app
    from app.modules.chat.dependencies import get_embedding_client

    # .env of a developer may hold real values; tests must not depend on them
    for name in ("frontend_url", "sslcommerz_store_id", "sslcommerz_store_password"):
        monkeypatch.setattr(get_settings(), name, None)
    app = create_app()
    # test kokhono asol embedding service e jay na, jei test lage se nijer fake dey
    app.dependency_overrides[get_embedding_client] = lambda: None
    return app


@pytest.fixture
async def client(app):
    # raise_app_exceptions=False lets us check the 500 response body
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client


# ---- fixtures that need a real PostgreSQL (docker compose up -d) ----


@pytest.fixture(scope="session")
def test_database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL") or dotenv_values(ENV_FILE).get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    # tests delete everything, so never allow a development or production database
    if not (make_url(url).database or "").endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must point to a database whose name ends with _test")
    return url


@pytest.fixture(scope="session")
def alembic_config(test_database_url) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.attributes["database_url"] = test_database_url
    return config


@pytest.fixture(scope="session")
def migrated_database(alembic_config) -> None:
    # fresh schema from the real migrations, not from create_all()
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")


@pytest.fixture
async def session_factory(migrated_database, test_database_url):
    engine = create_async_engine(test_database_url, poolclass=NullPool)
    yield async_sessionmaker(engine, expire_on_commit=False)

    # protita test er por table khali kore dei
    tables = ", ".join(Base.metadata.tables)
    async with engine.begin() as connection:
        await connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    await engine.dispose()


@pytest.fixture
async def api(app, client, session_factory):
    """HTTP client whose requests use the test database."""

    async def test_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = test_session
    return client


@pytest.fixture
def create_user(session_factory):
    async def create(email: str = "player@example.com", role=UserRole.PLAYER, **extra) -> User:
        user = User(
            name="Test User",
            email=email,
            phone="01700000000",
            password_hash=hash_password(TEST_PASSWORD),
            role=role,
            email_verified_at=extra.pop("email_verified_at", datetime.now(UTC)),
            **extra,
        )
        async with session_factory() as session:
            session.add(user)
            await session.commit()
            await session.refresh(user)
        return user

    return create


def token_in_mail(message) -> str:
    """The verification token inside the link of a captured email."""
    body = message.get_body(preferencelist=("plain",)).get_content()
    return body.split("token=")[1].split()[0]


def auth_headers(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
async def admin_headers(create_user):
    return auth_headers(await create_user("admin@example.com", role=UserRole.ADMIN))


@pytest.fixture
async def player_headers(create_user):
    return auth_headers(await create_user("player@example.com"))


@pytest.fixture(name="auth_headers")
def auth_headers_fixture():
    return auth_headers
