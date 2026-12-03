import { Link, useParams } from 'react-router'
import { ArrowLeft, Printer } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { ErrorState } from '@/components/common/states'
import { StatusBadge } from '@/components/common/StatusBadge'
import { useInvoice } from '@/api/hooks'
import { dayOf, money, timeOf } from '@/lib/format'

export function InvoicePage() {
  const id = Number(useParams().id)
  const invoice = useInvoice(id)
  const data = invoice.data

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <div className="mb-5 flex items-center justify-between gap-3 print:hidden">
        <Link to={`/bookings/${id}`} className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground">
          <ArrowLeft className="size-4" /> Back to booking
        </Link>
        {data && (
          <Button variant="outline" onClick={() => window.print()}>
            <Printer className="size-4" /> Print / save as PDF
          </Button>
        )}
      </div>

      {invoice.isPending && <Skeleton className="h-96 rounded-3xl" />}
      {invoice.error && <ErrorState error={invoice.error} retry={() => invoice.refetch()} />}

      {data && (
        <article className="rounded-3xl border bg-card p-6 shadow-sm sm:p-8 print:border-0 print:p-0 print:shadow-none">
          <header className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h1 className="font-display text-3xl font-bold text-primary">FUTSORA</h1>
              <p className="mt-1 text-sm text-muted-foreground">Invoice {data.invoice_number}</p>
              <p className="text-sm text-muted-foreground">Issued {dayOf(data.issued_at)}</p>
            </div>
            <div className="text-sm sm:text-right">
              <StatusBadge status={data.booking_status} />
              <p className="mt-2 font-semibold">{data.venue.name}</p>
              {data.venue.address && <p className="text-muted-foreground">{data.venue.address}</p>}
              {data.venue.phone && <p className="text-muted-foreground">{data.venue.phone}</p>}
            </div>
          </header>

          <section className="mt-6 text-sm">
            <p className="text-xs text-muted-foreground">Billed to</p>
            <p className="font-semibold">{data.customer.name}</p>
            {data.customer.email && <p className="text-muted-foreground">{data.customer.email}</p>}
          </section>

          <div className="mt-6 overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left text-xs text-muted-foreground">
                  <th className="py-2">Item</th>
                  <th className="py-2">When</th>
                  <th className="py-2 text-right">Amount</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b">
                  <td className="py-3">{data.court} · {data.sport}<br /><span className="text-xs text-muted-foreground">{data.slots} x {data.slot_minutes} min</span></td>
                  <td className="py-3">{dayOf(data.start_at)}<br />{timeOf(data.start_at)} - {timeOf(data.end_at)}</td>
                  <td className="py-3 text-right font-medium">{money(data.total_price)}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <h2 className="mt-6 text-sm font-semibold">Payments</h2>
          {data.payments.length === 0 ? (
            <p className="mt-2 text-sm text-muted-foreground">No payment yet.</p>
          ) : (
            <ul className="mt-2 divide-y text-sm">
              {data.payments.map((payment) => (
                <li key={payment.reference} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <span>
                    {payment.payment_type} · {payment.method}
                    <span className="block text-xs text-muted-foreground">
                      {payment.paid_at ? `${dayOf(payment.paid_at)} ${timeOf(payment.paid_at)}` : '-'} · {payment.reference}
                    </span>
                  </span>
                  <span className="font-medium">{money(payment.amount)}</span>
                </li>
              ))}
            </ul>
          )}

          <dl className="mt-6 ml-auto max-w-xs space-y-1.5 text-sm">
            <div className="flex justify-between"><dt>Total</dt><dd>{money(data.total_price)}</dd></div>
            <div className="flex justify-between"><dt>Paid</dt><dd>{money(data.amount_paid)}</dd></div>
            {Number(data.refunded) > 0 && <div className="flex justify-between"><dt>Refunded</dt><dd>{money(data.refunded)}</dd></div>}
            <div className="flex justify-between border-t pt-2 text-base font-bold"><dt>Balance due</dt><dd>{money(data.balance_due)}</dd></div>
          </dl>

          <p className="mt-8 text-xs text-muted-foreground">Booking #{data.booking_id}. FUTSORA is a university project; this invoice uses demo data.</p>
        </article>
      )}
    </div>
  )
}
