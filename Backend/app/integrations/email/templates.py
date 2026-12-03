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
    name: str, booking_id: int, court: str, venue: str, when: str, total: str, paid: str, link: str
) -> tuple[str, str, str]:
    subject = f"Booking #{booking_id} confirmed"
    text = (
        f"Hi {name},\n\nYour booking is confirmed.\n\n"
        f"Booking: #{booking_id}\nCourt: {court}, {venue}\nWhen: {when}\n"
        f"Total: {total} BDT\nPaid so far: {paid} BDT\n\nDetails: {link}\n"
    )
    rows = "".join(
        f'<tr><td style="padding:4px 12px 4px 0;color:#64748b">{escape(k)}</td>'
        f"<td><b>{escape(v)}</b></td></tr>"
        for k, v in (
            ("Booking", f"#{booking_id}"),
            ("Court", f"{court}, {venue}"),
            ("When", when),
            ("Total", f"{total} BDT"),
            ("Paid so far", f"{paid} BDT"),
        )
    )
    html = _wrap(
        "Your booking is confirmed",
        f"<p>Hi {escape(name)}, see you on the pitch!</p><table>{rows}</table>"
        + _button(link, "View booking"),
    )
    return subject, text, html
