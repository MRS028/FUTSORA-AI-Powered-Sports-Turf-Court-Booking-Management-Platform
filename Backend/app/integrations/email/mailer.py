"""Sends email through SMTP (Gmail works with an app password).

Sending never raises: a mail problem must not break registration or a payment.
"""

import logging
import smtplib
import ssl
from email.message import EmailMessage

from starlette.concurrency import run_in_threadpool

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

SMTP_TIMEOUT_SECONDS = 15


def deliver(settings: Settings, message: EmailMessage) -> None:
    """Blocking SMTP call. Tests replace this function."""
    assert settings.smtp_host and settings.smtp_user and settings.smtp_pass
    context = ssl.create_default_context()
    password = settings.smtp_pass.get_secret_value()
    if settings.smtp_port == 465:
        server: smtplib.SMTP = smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=SMTP_TIMEOUT_SECONDS, context=context
        )
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=SMTP_TIMEOUT_SECONDS)
    with server:
        if settings.smtp_port != 465:
            server.starttls(context=context)
        server.login(settings.smtp_user, password)
        server.send_message(message)


async def send_email(
    to: str,
    subject: str,
    text: str,
    html: str,
    attachments: list[tuple[str, str]] | None = None,
) -> bool:
    """Return True if the mail was handed to the SMTP server.

    attachments: (file name, HTML text) pairs.
    """
    settings = get_settings()
    if not settings.email_enabled:
        # development without SMTP: the text (with the link) is visible in the log
        logger.warning("Email is not configured, not sent. To: %s | %s\n%s", to, subject, text)
        return False

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = f"{settings.app_name} <{settings.email_from}>"
    message["To"] = to
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    for filename, content in attachments or []:
        message.add_attachment(content.encode(), maintype="text", subtype="html", filename=filename)
    try:
        await run_in_threadpool(deliver, settings, message)
    except Exception:  # noqa: BLE001 - any SMTP or network error ends up here
        logger.exception("Could not send email to %s", to)
        return False
    logger.info("Email sent to %s: %s", to, subject)
    return True
