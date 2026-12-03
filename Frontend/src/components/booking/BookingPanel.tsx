import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { toast } from 'sonner'
import { CalendarClock, Loader2, Lock, Tag, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { ApiError } from '@/api/client'
import { useCreateBooking, useInitPayment, useQuote } from '@/api/hooks'
import type { Slot } from '@/api/types'
import { useAuth } from '@/stores/auth'
import { dayOf, money, timeOf } from '@/lib/format'

interface Props {
  courtId: number
  selected: Slot[] // slots in time order, one after the other
  terms?: string | null // the venue's terms and conditions, the customer must accept them
  onClear: () => void
}

export function BookingPanel({ courtId, selected, terms, onClear }: Props) {
  const [agreed, setAgreed] = useState(false)
  const navigate = useNavigate()
  const token = useAuth((state) => state.token)
  const quote = useQuote()
  const createBooking = useCreateBooking()
  const initPayment = useInitPayment()

  const first = selected[0]
  const last = selected[selected.length - 1]
  const estimate = selected.reduce((sum, slot) => sum + Number(slot.price), 0)

  // the server calculates the real price (membership discount, advance), we only ask for it
  const { mutate: askQuote, reset: resetQuote } = quote
  useEffect(() => {
    if (!token || !first || !last) {
      resetQuote()
      return
    }
    askQuote({ court_id: courtId, start_at: first.start_at, end_at: last.end_at })
  }, [token, courtId, first?.start_at, last?.end_at]) // eslint-disable-line react-hooks/exhaustive-deps

  const busy = createBooking.isPending || initPayment.isPending

  async function bookAndPay() {
    if (!first || !last) return
    try {
      const booking = await createBooking.mutateAsync({
        court_id: courtId,
        start_at: first.start_at,
        end_at: last.end_at,
        accepted_terms: agreed,
      })
      try {
        // the payment page of SSLCommerz opens in this tab; the API sends the player back to /payment/result
        const checkout = await initPayment.mutateAsync({ booking_id: booking.id, payment_type: 'advance' })
        window.location.href = checkout.checkout_url
      } catch (error) {
        toast.error(error instanceof ApiError ? error.message : 'Could not start the payment')
        toast.info('Your slot is held. You can pay from My bookings.')
        navigate(`/bookings/${booking.id}`)
      }
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : 'Could not create the booking')
    }
  }

  if (selected.length === 0) {
    return (
      <div className="rounded-3xl border border-dashed p-6 text-center">
        <div className="mx-auto mb-3 grid size-11 place-items-center rounded-full bg-muted text-muted-foreground">
          <CalendarClock className="size-5" />
        </div>
        <p className="font-medium">Select your time</p>
        <p className="mt-1 text-sm text-muted-foreground">Tap one slot, or several slots one after the other.</p>
      </div>
    )
  }

  const q = quote.data
  return (
    <div className="rounded-3xl border bg-card p-6 shadow-xl shadow-primary/5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs text-muted-foreground">Your booking</p>
          <p className="font-display text-lg font-semibold">{dayOf(first.start_at)}</p>
          <p className="text-sm text-muted-foreground">
            {timeOf(first.start_at)} - {timeOf(last.end_at)} · {selected.length} slot{selected.length > 1 ? 's' : ''}
          </p>
        </div>
        <Button variant="ghost" size="icon" onClick={onClear} aria-label="Clear selection">
          <X className="size-4" />
        </Button>
      </div>

      <Separator className="my-4" />

      <dl className="space-y-2 text-sm">
        <div className="flex justify-between">
          <dt className="text-muted-foreground">Subtotal</dt>
          <dd>{money(q?.subtotal ?? estimate)}</dd>
        </div>
        {q && q.price_notes && q.price_notes.length > 0 && (
          <div className="text-xs text-muted-foreground">Price includes: {q.price_notes.join(', ')}</div>
        )}
        {q && Number(q.discount_amount) > 0 && (
          <div className="flex justify-between text-success">
            <dt className="inline-flex items-center gap-1"><Tag className="size-3.5" /> Member discount ({Number(q.discount_percent)}%)</dt>
            <dd>- {money(q.discount_amount)}</dd>
          </div>
        )}
        <div className="flex justify-between pt-1 text-base font-semibold">
          <dt>Total</dt>
          <dd>{money(q?.total_price ?? estimate)}</dd>
        </div>
        {q && (
          <div className="flex justify-between rounded-xl bg-primary/10 px-3 py-2.5 font-medium text-primary">
            <dt>Pay now (advance)</dt>
            <dd>{money(q.advance_amount)}</dd>
          </div>
        )}
      </dl>

      {quote.isPending && token && <p className="mt-3 text-xs text-muted-foreground">Calculating the final price…</p>}
      {quote.error && <p className="mt-3 text-sm text-destructive">{quote.error instanceof ApiError ? quote.error.message : 'Could not get a price'}</p>}

      {token && terms && (
        <div className="mt-4 text-sm">
          <details className="rounded-xl border bg-muted/40 px-3 py-2">
            <summary className="cursor-pointer font-medium">Venue terms and conditions</summary>
            <p className="mt-2 max-h-40 overflow-y-auto text-xs leading-relaxed whitespace-pre-line text-muted-foreground">{terms}</p>
          </details>
          <label className="mt-3 flex items-start gap-2 text-xs">
            <input type="checkbox" className="mt-0.5 size-4 accent-primary" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
            I have read and agree to the venue&apos;s terms and conditions.
          </label>
        </div>
      )}

      {token ? (
        <Button size="lg" className="mt-5 h-12 w-full text-base" onClick={bookAndPay} disabled={busy || !!quote.error || !q || (!!terms && !agreed)}>
          {busy ? <Loader2 className="size-4 animate-spin" /> : <Lock className="size-4" />}
          Book and pay advance
        </Button>
      ) : (
        <Button size="lg" className="mt-5 h-12 w-full text-base" render={<Link to="/login" state={{ from: `/courts/${courtId}` }} />}>
          Sign in to book
        </Button>
      )}
      <p className="mt-3 text-center text-xs text-muted-foreground">
        Your slot is held while you pay. Payment is handled by SSLCommerz; we never see your card.
      </p>
    </div>
  )
}
