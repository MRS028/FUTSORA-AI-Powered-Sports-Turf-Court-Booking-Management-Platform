"""Turns an invoice into text and HTML. Every value is escaped, because names are typed by users."""

from datetime import datetime
from html import escape

from app.core.config import get_settings
from app.modules.bookings.schemas.invoice import InvoiceResponse


def _local(value: datetime) -> str:
    return f"{value.astimezone(get_settings().timezone):%a, %d %b %Y %H:%M}"


def rows_of(invoice: InvoiceResponse) -> list[tuple[str, str]]:
    """The main lines of the invoice as (label, value)."""
    start = invoice.start_at.astimezone(get_settings().timezone)
    end = invoice.end_at.astimezone(get_settings().timezone)
    rows = [
        ("Invoice", invoice.invoice_number),
        ("Booking", f"#{invoice.booking_id} ({invoice.booking_status})"),
        ("Court", f"{invoice.court}, {invoice.venue.name}"),
        ("When", f"{start:%a, %d %b %Y} {start:%H:%M} - {end:%H:%M}"),
        ("Slots", f"{invoice.slots} x {invoice.slot_minutes} minutes"),
        ("Total", f"{invoice.total_price} {invoice.currency}"),
        ("Paid", f"{invoice.amount_paid} {invoice.currency}"),
    ]
    if invoice.refunded:
        rows.append(("Refunded", f"{invoice.refunded} {invoice.currency}"))
    rows.append(("Balance due", f"{invoice.balance_due} {invoice.currency}"))
    return rows


def invoice_text(invoice: InvoiceResponse) -> str:
    lines = [f"{label}: {value}" for label, value in rows_of(invoice)]
    for payment in invoice.payments:
        lines.append(
            f"Payment {payment.reference}: {payment.amount} {invoice.currency} "
            f"({payment.payment_type}, {payment.method}, {payment.status})"
        )
    return "\n".join(lines)


def invoice_table(invoice: InvoiceResponse) -> str:
    """Small HTML table, used in the email body."""
    body = "".join(
        f'<tr><td style="padding:4px 12px 4px 0;color:#64748b">{escape(label)}</td>'
        f"<td><b>{escape(value)}</b></td></tr>"
        for label, value in rows_of(invoice)
    )
    return f"<table>{body}</table>"


def paid_on(value: datetime | None) -> str:
    return escape(_local(value)) if value else "-"


def invoice_document(invoice: InvoiceResponse) -> str:
    """A complete page, sent as an attachment. Open it in a browser and print or save as PDF."""
    payments = (
        "".join(
            f"<tr><td>{paid_on(p.paid_at)}</td>"
            f"<td>{escape(p.payment_type)}</td><td>{escape(p.method)}</td>"
            f"<td>{escape(p.reference)}</td><td style='text-align:right'>{p.amount}</td></tr>"
            for p in invoice.payments
        )
        or "<tr><td colspan='5'>No payment yet</td></tr>"
    )
    start = invoice.start_at.astimezone(get_settings().timezone)
    end = invoice.end_at.astimezone(get_settings().timezone)
    venue_phone = f"<br>{escape(invoice.venue.phone)}" if invoice.venue.phone else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Invoice {escape(invoice.invoice_number)}</title>
<style>
body{{font-family:Arial,sans-serif;color:#0f172a;max-width:720px;margin:24px auto;padding:0 16px}}
h1{{color:#16a34a;margin:0}} table{{width:100%;border-collapse:collapse;margin:12px 0}}
th,td{{padding:8px;border-bottom:1px solid #e2e8f0;text-align:left;font-size:14px}}
.total td{{font-weight:bold;font-size:16px}} .muted{{color:#64748b;font-size:13px}}
.head{{display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px}}
</style></head><body>
<div class="head"><div><h1>FUTSORA</h1>
<div class="muted">Invoice {escape(invoice.invoice_number)}<br>
Issued {escape(_local(invoice.issued_at))}</div></div>
<div class="muted"><b>{escape(invoice.venue.name)}</b><br>
{escape(invoice.venue.address or "")}{venue_phone}</div></div>
<p class="muted">Billed to<br><b style="color:#0f172a">{escape(invoice.customer.name)}</b><br>
{escape(invoice.customer.email or "")}</p>
<table><tr><th>Item</th><th>When</th><th style="text-align:right">Amount</th></tr>
<tr><td>{escape(invoice.court)} ({invoice.slots} x {invoice.slot_minutes} min)</td>
<td>{start:%a, %d %b %Y} {start:%H:%M} - {end:%H:%M}</td>
<td style="text-align:right">{invoice.total_price}</td></tr>
<tr class="total"><td colspan="2">Total ({invoice.currency})</td>
<td style="text-align:right">{invoice.total_price}</td></tr></table>
<h3>Payments</h3>
<table><tr><th>Date</th><th>Type</th><th>Method</th><th>Reference</th>
<th style="text-align:right">Amount</th></tr>{payments}</table>
<table><tr><td>Paid</td><td style="text-align:right">{invoice.amount_paid}</td></tr>
<tr><td>Refunded</td><td style="text-align:right">{invoice.refunded}</td></tr>
<tr class="total"><td>Balance due</td>
<td style="text-align:right">{invoice.balance_due}</td></tr></table>
<p class="muted">Booking #{invoice.booking_id} - {escape(invoice.booking_status)}.
This invoice was made by FUTSORA, a university project (demo data).</p>
</body></html>"""
