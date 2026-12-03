import pytest
from pydantic import ValidationError

from app.core.config import ConfigurationError, Settings, load_settings

VALID = {
    "database_url": "postgresql+asyncpg://user:pass@localhost:5432/db",
    "jwt_secret_key": "a" * 40,
}


def build_settings(**overrides) -> Settings:
    # _env_file=None: tests must not depend on a developer's real .env
    return Settings(_env_file=None, **{**VALID, "app_env": "testing", **overrides})


def test_valid_settings_load_and_secrets_are_masked():
    settings = build_settings()

    assert settings.api_v1_prefix == "/api/v1"
    assert "pass" not in str(settings.database_url)


def test_short_jwt_secret_is_rejected():
    with pytest.raises(ValidationError):
        build_settings(jwt_secret_key="short")


def test_sync_database_url_is_rejected():
    with pytest.raises(ValidationError):
        build_settings(database_url="postgresql://user:pass@localhost/db")


def test_live_url_with_sandbox_flag_is_rejected():
    with pytest.raises(ValidationError):
        build_settings(
            sslcommerz_is_sandbox=True,
            sslcommerz_base_url="https://securepay.sslcommerz.com",
        )


def test_production_requires_integration_secrets():
    with pytest.raises(ValidationError, match="SSLCOMMERZ_STORE_PASSWORD"):
        build_settings(app_env="production")


def test_production_does_not_need_the_embedding_service():
    with pytest.raises(ValidationError) as error:
        build_settings(app_env="production")

    assert "EMBEDDING" not in str(error.value)  # optional: only the venue rules search needs it


def test_startup_error_names_the_setting_but_hides_the_value(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "secret-value")

    with pytest.raises(ConfigurationError) as error:
        load_settings()

    assert "JWT_SECRET_KEY" in str(error.value)
    assert "secret-value" not in str(error.value)
