"""Application settings, loaded from environment variables and the .env file."""

from functools import lru_cache
from pathlib import Path
from typing import Literal, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env file ta repository root e thake (Backend folder er ek dhap upore)
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"

# these are only mandatory in production
# (embedding_* is optional: without it the assistant works but cannot search the venue rules)
PRODUCTION_REQUIRED_FIELDS = (
    "llm_provider",
    "llm_api_key",
    "llm_model",
    "sslcommerz_store_id",
    "sslcommerz_store_password",
    "sslcommerz_base_url",
    "payment_success_url",
    "payment_fail_url",
    "payment_cancel_url",
    "payment_ipn_url",
    "frontend_url",
    "smtp_host",
    "smtp_user",
    "smtp_pass",
    "email_from",
)


class ConfigurationError(RuntimeError):
    """Raised when the app cannot start because of bad configuration."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # "KEY=" is treated the same as a missing key
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_name: str = "FUTSORA"
    app_env: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: SecretStr

    # venue opening hours and prices are read in this time zone
    venue_timezone: str = "Asia/Dhaka"
    # Python weekday numbers: Monday = 0, so 4 and 5 are Friday and Saturday
    weekend_days: list[int] = [4, 5]

    jwt_secret_key: SecretStr
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = 60

    llm_provider: str | None = None
    llm_api_key: SecretStr | None = None
    llm_model: str | None = None
    llm_timeout: float = 30
    # ek prosne model koybar tool chaite parbe
    chat_max_tool_rounds: int = Field(4, ge=3, le=5)

    embedding_service_url: str | None = None
    embedding_model: str | None = None
    embedding_dimension: int | None = None
    # chunk er cosine score eita er niche hole answer hishebe dhori na
    knowledge_min_score: float = Field(0.82, ge=0, le=1)
    knowledge_top_k: int = Field(4, ge=3, le=5)

    # rate limits (needs at least 1). Login: per IP and email in 5 minutes
    rate_limit_login: int = Field(10, ge=1)
    rate_limit_register: int = Field(10, ge=1)  # per IP per hour
    rate_limit_chat: int = Field(20, ge=1)  # per user per minute
    # a player may hold at most this many unpaid bookings at once
    max_pending_bookings: int = Field(3, ge=1)
    # every FUTSORA slot is 90 minutes; the API refuses other lengths (tests allow 60 as well)
    allowed_slot_minutes: list[int] = Field([90])

    # MCP server: Host names allowed on /mcp when deployed (JSON list, empty = localhost only)
    mcp_allowed_hosts: list[str] = []
    # stdio e kono HTTP header nai, tai login kora token ekhane dite hoy (sensitive tool er jonno)
    mcp_access_token: SecretStr | None = None

    sslcommerz_store_id: str | None = None
    sslcommerz_store_password: SecretStr | None = None
    sslcommerz_is_sandbox: bool = True
    sslcommerz_base_url: str | None = None

    payment_success_url: str | None = None
    payment_fail_url: str | None = None
    payment_cancel_url: str | None = None
    payment_ipn_url: str | None = None

    frontend_url: str | None = None

    # email (Gmail: smtp.gmail.com, port 587, and an app password, not the normal password)
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_pass: SecretStr | None = None
    email_from: str | None = None
    # Cloudinary stores the venue and court photos (optional; without it uploads answer 503)
    cloudinary_cloud_name: str | None = None
    cloudinary_api_key: str | None = None
    cloudinary_api_secret: SecretStr | None = None
    cloudinary_folder: str = "futsora"

    # how long the link in the verification email works
    email_verify_hours: int = Field(24, ge=1)

    # password for the demo accounts made by scripts/seed.py (never used in production)
    seed_password: SecretStr | None = None

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("venue_timezone")
    @classmethod
    def check_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("is not a known time zone") from None
        return value

    @field_validator("weekend_days")
    @classmethod
    def check_weekend_days(cls, value: list[int]) -> list[int]:
        if any(day not in range(7) for day in value):
            raise ValueError("days must be between 0 (Monday) and 6 (Sunday)")
        return value

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo(self.venue_timezone)

    @property
    def cloudinary_enabled(self) -> bool:
        return bool(
            self.cloudinary_cloud_name and self.cloudinary_api_key and self.cloudinary_api_secret
        )

    @property
    def email_enabled(self) -> bool:
        return bool(self.smtp_host and self.smtp_user and self.smtp_pass and self.email_from)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @field_validator("database_url")
    @classmethod
    def check_database_url(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().startswith("postgresql+asyncpg://"):
            raise ValueError("must start with postgresql+asyncpg://")
        return value

    @field_validator("jwt_secret_key")
    @classmethod
    def check_jwt_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("must be at least 32 characters long")
        return value

    @model_validator(mode="after")
    def check_sslcommerz_url(self) -> Self:
        # sandbox flag ar URL mile na gele bhul kore live e payment jete pare
        if self.sslcommerz_base_url:
            url_is_sandbox = "sandbox" in self.sslcommerz_base_url
            if url_is_sandbox != self.sslcommerz_is_sandbox:
                raise ValueError("SSLCOMMERZ_BASE_URL does not match SSLCOMMERZ_IS_SANDBOX")
        return self

    @model_validator(mode="after")
    def check_production_settings(self) -> Self:
        if not self.is_production:
            return self

        missing = [name.upper() for name in PRODUCTION_REQUIRED_FIELDS if not getattr(self, name)]
        if missing:
            raise ValueError(f"missing in production: {', '.join(missing)}")
        if self.debug:
            raise ValueError("DEBUG must be false in production")
        return self


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as error:
        # Only the setting name and reason are shown, never the value.
        problems = []
        for item in error.errors():
            name = ".".join(str(part) for part in item["loc"]).upper() or "SETTINGS"
            problems.append(f"  - {name}: {item['msg']}")
        message = "Invalid configuration. Check your .env file:\n" + "\n".join(problems)
        raise ConfigurationError(message) from None


@lru_cache
def get_settings() -> Settings:
    return load_settings()
