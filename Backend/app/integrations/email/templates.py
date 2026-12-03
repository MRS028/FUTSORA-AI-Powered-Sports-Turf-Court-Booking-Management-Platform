"""Text and HTML of the emails. User supplied values are escaped before they go into HTML."""

from html import escape


def _wrap(title: str, body_html: str) -> str:
    return f"""<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;\
padding:24px;color:#0f172a">
<h2 style="color:#16a34a;margin:0 0 16px">FUTSORA</h2>
<h3 style="margin:0 0 12px">{escape(title)}</h3>
{body_html}
<p style="color:#64748b;font-size:12px;margin-top:32px">
If you did not expect this email, you can ignore it.</p>
</div>"""


def _button(link: str, label: str) -> str:
    return (
        f'<p><a href="{escape(link)}" style="background:#16a34a;color:#fff;padding:12px 20px;'
        f'border-radius:8px;text-decoration:none;display:inline-block">{escape(label)}</a></p>'
        f'<p style="font-size:12px;color:#64748b">Or open this link: {escape(link)}</p>'
    )


def verification_email(name: str, link: str, hours: int) -> tuple[str, str, str]:
    subject = "Confirm your FUTSORA account"
    text = (
        f"Hi {name},\n\nWelcome to FUTSORA. Open this link to confirm your email and "
        f"activate your account:\n{link}\n\nThe link works for {hours} hours.\n"
    )
    html = _wrap(
        "Confirm your email",
        f"<p>Hi {escape(name)}, welcome to FUTSORA.</p>"
        "<p>Confirm your email address to activate your account.</p>"
        + _button(link, "Confirm my account")
        + f"<p>The link works for {hours} hours.</p>",
    )
    return subject, text, html


def booking_confirmed_email(
    name: str,
    booking_id: int,
    invoice_text: str,
    invoice_table_html: str,
    link: str,
    invoice_link: str,
) -> tuple[str, str, str]:
    """The invoice goes in the body (a ready made table) and is also attached as a file."""
    subject = f"Booking #{booking_id} confirmed"
    text = (
        f"Hi {name},\n\nYour booking is confirmed. Your invoice is below and attached.\n\n"
        f"{invoice_text}\n\nBooking: {link}\nInvoice: {invoice_link}\n"
    )
    html = _wrap(
        "Your booking is confirmed",
        f"<p>Hi {escape(name)}, see you on the pitch! Your invoice is below and attached.</p>"
        + invoice_table_html
        + _button(link, "View booking")
        + f'<p><a href="{escape(invoice_link)}">Open the invoice</a></p>',
    )
    return subject, text, html


def notification_email(name: str, title: str, body: str, link: str | None) -> tuple[str, str, str]:
    """The email copy of an in-app notification."""
    text = f"Hi {name},\n\n{body}\n" + (f"\nOpen: {link}\n" if link else "")
    html_body = f"<p>Hi {escape(name)},</p><p>{escape(body)}</p>"
    if link:
        html_body += _button(link, "Open FUTSORA")
    return title, text, _wrap(title, html_body)
