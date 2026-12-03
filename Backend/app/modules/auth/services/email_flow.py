"""Emails of the sign-up flow.

They run in the background, so they never use the request's database session.
"""

from app.core.config import get_settings
from app.core.security import create_email_token
from app.integrations.email.mailer import send_email
from app.integrations.email.templates import verification_email

DEV_FRONTEND_URL = "http://localhost:5173"


def frontend_base() -> str:
    return (get_settings().frontend_url or DEV_FRONTEND_URL).rstrip("/")


async def send_verification_email(user_id: int, email: str, name: str) -> bool:
    settings = get_settings()
    link = f"{frontend_base()}/verify-email?token={create_email_token(user_id, email)}"
    subject, text, html = verification_email(name, link, settings.email_verify_hours)
    return await send_email(email, subject, text, html)
