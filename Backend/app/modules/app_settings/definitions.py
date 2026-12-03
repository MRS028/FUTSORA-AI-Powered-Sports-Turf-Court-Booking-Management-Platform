"""The list of settings an admin may change. Anything not listed here cannot be changed."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from app.core.config import get_settings

Kind = Literal["bool", "int", "float", "text"]


@dataclass(frozen=True)
class SettingDef:
    key: str
    group: Literal["ai", "booking", "accounts"]
    label: str
    description: str
    kind: Kind
    default: Callable[[], Any]  # the value from .env, used until an admin changes it
    minimum: float | None = None
    maximum: float | None = None
    max_length: int = 1000


DEFINITIONS: tuple[SettingDef, ...] = (
    SettingDef(
        "assistant_enabled",
        "ai",
        "AI assistant is on",
        "Turn the assistant off for everyone, for example while you change prices.",
        "bool",
        lambda: True,
    ),
    SettingDef(
        "assistant_guests_allowed",
        "ai",
        "Guests can use the assistant",
        "When off, only signed in users can chat. Every question costs money.",
        "bool",
        lambda: True,
    ),
    SettingDef(
        "assistant_model",
        "ai",
        "Model name",
        "Empty uses the server's model. The API key can only be set on the server.",
        "text",
        lambda: get_settings().llm_model or "",
        max_length=100,
    ),
    SettingDef(
        "assistant_max_tool_rounds",
        "ai",
        "Most lookups per question",
        "How many times the assistant may call its tools before it must answer.",
        "int",
        lambda: get_settings().chat_max_tool_rounds,
        minimum=1,
        maximum=8,
    ),
    SettingDef(
        "assistant_instructions",
        "ai",
        "Extra instructions",
        "Added to the assistant's rules, like a greeting style or an offer. No secrets here.",
        "text",
        lambda: "",
        max_length=1000,
    ),
    SettingDef(
        "knowledge_min_score",
        "ai",
        "Venue rules search: minimum match",
        "0 to 1. Higher gives 'not found' more often (safe); lower lets weak matches through.",
        "float",
        lambda: get_settings().knowledge_min_score,
        minimum=0.5,
        maximum=0.99,
    ),
    SettingDef(
        "max_pending_bookings",
        "booking",
        "Unpaid bookings one player may hold",
        "Stops one person from holding many slots without paying.",
        "int",
        lambda: get_settings().max_pending_bookings,
        minimum=1,
        maximum=20,
    ),
    SettingDef(
        "email_notifications",
        "booking",
        "Also email important notifications",
        "Players get an email copy of cancellations, payments and refunds. "
        "Needs the email server to be set up.",
        "bool",
        lambda: True,
    ),
    SettingDef(
        "auto_refund_on_cancel",
        "booking",
        "Refund online payments automatically on cancel",
        "When a booking is cancelled, ask the gateway to refund the amount the venue policy "
        "allows. Cash payments and cancellations inside the no-refund window are left to staff.",
        "bool",
        lambda: True,
    ),
    SettingDef(
        "registration_open",
        "accounts",
        "New people can sign up",
        "Turn off to stop new accounts. Existing users can still sign in.",
        "bool",
        lambda: True,
    ),
)

BY_KEY = {item.key: item for item in DEFINITIONS}
