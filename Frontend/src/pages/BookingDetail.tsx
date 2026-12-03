import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { toast } from 'sonner'
import { ArrowLeft, CalendarClock, CreditCard, FileText, Loader2, MapPin, XCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { ErrorState } from '@/components/common/states'
import { StatusBadge } from '@/components/common/StatusBadge'
import { ApiError } from '@/api/client'
import { useBooking, useBookingPayments, useCancelBooking, useCourt, useInitPayment, usePaymentRefunds, useVenue } from '@/api/hooks'
import { dayOf, money, timeOf } from '@/lib/format'

// refunds of one payment, so the customer can see where the money is
function PaymentRefunds({ paymentId, enabled }: { paymentId: number; enabled: boolean }) {
  const refunds = usePaymentRefunds(paymentId, enabled)
  if (!refunds.data || refunds.data.items.length === 0) return null
  return (
    <ul className="mt-2 space-y-1">
      {refunds.data.items.map((refund) => (
        <li key={refund.id} className="flex items-center justify-between gap-3 text-xs text-muted-foreground">
          <span>Refund {money(refund.amount)}</span>
          <StatusBadge status={refund.status} />
        </li>
      ))}
    </ul>
  )
}

export function BookingDetailPage() {
  const id = Number(useParams().id)
  const booking = useBooking(id)
  const court = useCourt(booking.data?.court_id ?? 0)
  const venue = useVenue(court.data?.venue_id ?? 0)
  const payments = useBookingPayments(id)
  const cancel = useCancelBooking()
  const init = useInitPayment()
  const [confirming, setConfirming] = useState(false)

  if (booking.error) return <div className="mx-auto max-w-3xl px-4 py-16"><ErrorState error={booking.error} /></div>
  if (booking.isLoading || !booking.data) return <div className="mx-auto max-w-3xl px-4 py-10"><Skeleton className="h-96 rounded-3xl" /></div>
  const data = booking.data

  const unpaid = Number(data.total_price) - Number(data.advance_paid)
  const canPay = data.status === 'pending' || (data.status === 'confirmed' && unpaid > 0)
  const canCancel = data.status === 'pending' || data.status === 'confirmed'

  async function pay() {
    try {
      const checkout = await init.mutateAsync({
        booking_id: id,
        payment_type: data.status === 'pending' ? 'advance' : 'balance',
      })
      window.location.href = checkout.checkout_url
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : 'Could not start the payment')
    }
  }

  function doCancel() {
    cancel.mutate(id, {
      onSuccess: () => { toast.success('Booking cancelled'); setConfirming(false) },
      onError: (error) => { toast.error(error instanceof ApiError ? error.message : 'Could not cancel'); setConfirming(false) },
    })
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <Link to="/bookings" className="mb-6 inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="size-4" /> My bookings
      </Link>

      <div className="overflow-hidden rounded-3xl border bg-card">
        <div className="relative border-b p-6 md:p-8">
          <div className="bg-grid absolute inset-0 opacity-50" />
          <div className="relative flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-sm text-muted-foreground">Booking #{data.id}</p>
              <h1 className="mt-1 text-2xl font-bold md:text-3xl">{court.data?.name ?? 'Court'}</h1>
              {venue.data && <p className="mt-2 inline-flex items-center gap-1.5 text-sm text-muted-foreground"><MapPin className="size-4 text-primary" /> {venue.data.name}, {venue.data.area}</p>}
            </div>
            <StatusBadge status={data.status} className="px-3 py-1 text-sm" />
          </div>
        </div>

        <div className="space-y-6 p-6 md:p-8">
          <div className="flex items-center gap-3 rounded-2xl bg-muted/50 p-4">
            <CalendarClock className="size-6 text-primary" />
            <div>
              <p className="font-semibold">{dayOf(data.start_at)}</p>
              <p className="text-sm text-muted-foreground">{timeOf(data.start_at)} - {timeOf(data.end_at)}</p>
            </div>
          </div>

          <dl className="grid gap-3 sm:grid-cols-3">
            {[
              ['Total', money(data.total_price)],
              ['Paid', money(data.advance_paid)],
              ['Due', money(Math.max(unpaid, 0))],
            ].map(([label, value]) => (
              <div key={label} className="rounded-2xl border p-4">
                <dt className="text-xs text-muted-foreground">{label}</dt>
                <dd className="font-display text-2xl font-bold">{value}</dd>
              </div>
            ))}
          </dl>

          {data.status === 'pending' && data.hold_expires_at && (
            <p className="rounded-xl border border-warning/30 bg-warning/10 px-4 py-3 text-sm">
              Your slot is held until <b>{timeOf(data.hold_expires_at)}</b>. Pay the advance before then or it is released.
            </p>
          )}

          <div className="flex flex-wrap gap-3">
            <Button size="lg" variant="outline" render={<Link to={`/bookings/${id}/invoice`} />}>
              <FileText className="size-4" /> View invoice
            </Button>
            {canPay && (
              <Button size="lg" onClick={pay} disabled={init.isPending}>
                {init.isPending ? <Loader2 className="size-4 animate-spin" /> : <CreditCard className="size-4" />}
                {data.status === 'pending' ? 'Pay advance' : 'Pay the balance'}
              </Button>
            )}
            {canCancel && (
              <Button size="lg" variant="outline" onClick={() => setConfirming(true)}>
                <XCircle className="size-4" /> Cancel booking
              </Button>
            )}
          </div>

          <div>
            <h2 className="mb-3 text-lg font-bold">Payments</h2>
            {payments.data && payments.data.items.length > 0 ? (
              <ul className="divide-y rounded-2xl border">
                {payments.data.items.map((payment) => (
                  <li key={payment.id} className="flex items-center justify-between gap-4 px-4 py-3.5">
                    <div>
                      <p className="font-medium capitalize">{payment.payment_type} · {payment.gateway === 'offline' ? payment.method ?? 'offline' : 'SSLCommerz'}</p>
                      <p className="text-xs text-muted-foreground">{payment.transaction_id}</p>
                      <PaymentRefunds paymentId={payment.id} enabled={['paid', 'partially_refunded', 'refunded'].includes(payment.status)} />
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="font-semibold">{money(payment.amount)}</span>
                      <StatusBadge status={payment.status} />
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground">No payments yet.</p>
            )}
            <p className="mt-3 text-xs text-muted-foreground">If you cancelled a paid booking, the refund the venue approves shows under the payment.</p>
          </div>
        </div>
      </div>

      <Dialog open={confirming} onOpenChange={setConfirming}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Cancel this booking?</DialogTitle>
            <DialogDescription>
              The slot will be released. If you already paid, the refund depends on the venue's cancellation policy and is
              handled by the venue.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setConfirming(false)}>Keep booking</Button>
            <Button variant="destructive" onClick={doCancel} disabled={cancel.isPending}>
              {cancel.isPending && <Loader2 className="size-4 animate-spin" />} Yes, cancel
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
