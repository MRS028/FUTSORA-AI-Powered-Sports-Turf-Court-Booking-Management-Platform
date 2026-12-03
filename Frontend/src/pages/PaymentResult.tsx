import { useEffect } from 'react'
import { Link, useSearchParams } from 'react-router'
import { CheckCircle2, Clock, Loader2, XCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ErrorState } from '@/components/common/states'
import { useSyncPayment, usePayment } from '@/api/hooks'
import { money } from '@/lib/format'

// SSLCommerz sends the player here after paying. The page only ASKS the server; the browser coming back
// is never proof of payment. If the server still shows "pending", we ask it to check with the gateway.
export function PaymentResultPage() {
  const id = Number(useSearchParams()[0].get('payment_id'))
  const payment = usePayment(id, { poll: false })
  const sync = useSyncPayment()
  const status = payment.data?.status

  useEffect(() => {
    if (payment.data && (status === 'pending' || status === 'processing') && !sync.isPending && !sync.isSuccess) {
      sync.mutate(id)
    }
  }, [status]) // eslint-disable-line react-hooks/exhaustive-deps

  const current = sync.data?.status ?? status

  if (!id) return <div className="mx-auto max-w-md px-4 py-24"><ErrorState error={new Error('No payment given')} /></div>
  if (payment.error) return <div className="mx-auto max-w-md px-4 py-24"><ErrorState error={payment.error} /></div>

  const view =
    payment.isLoading || sync.isPending
      ? { icon: Loader2, spin: true, tone: 'text-muted-foreground', title: 'Checking your payment…', text: 'Please wait a moment.' }
      : current === 'paid' || current === 'partially_refunded'
        ? { icon: CheckCircle2, spin: false, tone: 'text-success', title: 'Payment received', text: 'Your booking is confirmed. See you on the court!' }
        : current === 'failed' || current === 'cancelled'
          ? { icon: XCircle, spin: false, tone: 'text-destructive', title: current === 'cancelled' ? 'Payment cancelled' : 'Payment failed', text: 'No money was taken. Your slot stays held for a short time, you can try again from My bookings.' }
          : { icon: Clock, spin: false, tone: 'text-warning', title: 'Payment is being checked', text: 'We are waiting for the bank. Check My bookings in a few minutes.' }

  const Icon = view.icon
  return (
    <div className="mx-auto max-w-md px-4 py-20 text-center">
      <div className="glass rounded-3xl p-10 shadow-2xl">
        <Icon className={`mx-auto size-16 ${view.tone} ${view.spin ? 'animate-spin' : ''}`} strokeWidth={1.5} />
        <h1 className="mt-5 text-2xl font-bold">{view.title}</h1>
        <p className="mt-2 text-sm text-muted-foreground">{view.text}</p>
        {payment.data && (
          <p className="mt-5 text-sm">Amount: <b>{money(payment.data.amount)}</b></p>
        )}
        <div className="mt-7 flex flex-col gap-2">
          {payment.data && <Button render={<Link to={`/bookings/${payment.data.booking_id}`} />}>View booking</Button>}
          {payment.data && <Button variant="outline" render={<Link to={`/bookings/${payment.data.booking_id}/invoice`} />}>View invoice</Button>}
          <Button variant="ghost" render={<Link to="/bookings" />}>My bookings</Button>
        </div>
      </div>
    </div>
  )
}
