import { useState } from 'react'
import { toast } from 'sonner'
import { Loader2, Undo2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { AdminHeader, Chips, Pager } from '@/components/admin/parts'
import { EmptyState, ErrorState } from '@/components/common/states'
import { StatusBadge } from '@/components/common/StatusBadge'
import { ApiError } from '@/api/client'
import { useAdminPayments, useBooking, useCreateRefund, useRefundQuote, useReviewPayment } from '@/api/hooks'
import type { Payment } from '@/api/types'
import { money } from '@/lib/format'

const VIEWS = [
  { value: 'all', label: 'All payments' },
  { value: 'attention', label: 'Needs attention' },
]
const STATUSES: { value: string | undefined; label: string }[] = [
  { value: undefined, label: 'Any status' },
  { value: 'paid', label: 'Paid' },
  { value: 'pending', label: 'Pending' },
  { value: 'processing', label: 'Processing' },
  { value: 'failed', label: 'Failed' },
  { value: 'refunded', label: 'Refunded' },
]

const WHO_CANCELLED: Record<string, string> = {
  customer: 'Cancelled by the customer',
  staff: 'Cancelled by staff',
  expired: 'Hold expired (not paid in time)',
}

// shows the state of the booking, so the admin can see which payments are for a cancelled booking
function BookingCell({ bookingId }: { bookingId: number }) {
  const booking = useBooking(bookingId)
  const data = booking.data
  return (
    <div>
      <p>#{bookingId}</p>
      {data && data.status === 'cancelled' && (
        <p className="text-xs text-destructive">{(data.cancelled_by && WHO_CANCELLED[data.cancelled_by]) || 'Cancelled'}</p>
      )}
    </div>
  )
}

function RefundDialog({ payment, onClose }: { payment: Payment | null; onClose: () => void }) {
  const quote = useRefundQuote(payment?.id ?? 0, !!payment)
  const refund = useCreateRefund()
  const [amount, setAmount] = useState('')
  const [reason, setReason] = useState('')

  function submit() {
    if (!payment) return
    refund.mutate(
      { paymentId: payment.id, reason, amount: amount || null },
      {
        onSuccess: (result) => {
          toast.success(`Refund ${result.status}`)
          setAmount(''); setReason(''); onClose()
        },
        onError: (e) => toast.error(e instanceof ApiError ? e.message : 'Could not start the refund'),
      },
    )
  }

  return (
    <Dialog open={!!payment} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Refund payment #{payment?.id}</DialogTitle>
          <DialogDescription>
            Paid {money(payment?.amount)}. Leave the amount empty to use the venue policy amount.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          {quote.data ? (
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-xl bg-muted/50 p-3"><p className="text-xs text-muted-foreground">By policy</p><p className="font-display text-lg font-bold">{money(quote.data.policy_amount)}</p></div>
              <div className="rounded-xl bg-muted/50 p-3"><p className="text-xs text-muted-foreground">Most you can refund</p><p className="font-display text-lg font-bold">{money(quote.data.refundable_amount)}</p></div>
            </div>
          ) : quote.error ? (
            <p className="text-sm text-destructive">{quote.error instanceof ApiError ? quote.error.message : 'No quote'}</p>
          ) : (
            <Skeleton className="h-16 rounded-xl" />
          )}
          <div className="space-y-1.5">
            <Label>Amount (optional)</Label>
            <Input type="number" min={0} placeholder="Policy amount" value={amount} onChange={(event) => setAmount(event.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label>Reason</Label>
            <Textarea placeholder="Why is this refunded?" value={reason} onChange={(event) => setReason(event.target.value)} />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Close</Button>
          <Button onClick={submit} disabled={refund.isPending || reason.trim().length < 3}>
            {refund.isPending && <Loader2 className="size-4 animate-spin" />} Refund
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export function AdminPaymentsPage() {
  const [view, setView] = useState('all')
  const [status, setStatus] = useState<string | undefined>()
  const [page, setPage] = useState(1)
  const { data, isLoading, error, refetch } = useAdminPayments({ status: view === 'all' ? status : undefined, page, size: 10 }, view === 'attention')
  const review = useReviewPayment()
  const [refunding, setRefunding] = useState<Payment | null>(null)

  function decide(payment: Payment, accept: boolean) {
    review.mutate({ id: payment.id, accept }, {
      onSuccess: () => toast.success(accept ? 'Payment accepted' : 'Payment rejected'),
      onError: (e) => toast.error(e instanceof ApiError ? e.message : 'Could not review'),
    })
  }

  return (
    <div>
      <AdminHeader title="Payments" text="Every payment attempt. Payments that need a human look are under 'Needs attention'." />
      <div className="mb-3"><Chips value={view} options={VIEWS} onChange={(value) => { setView(value); setPage(1) }} /></div>
      {view === 'all' && <div className="mb-5"><Chips value={status} options={STATUSES} onChange={(value) => { setStatus(value); setPage(1) }} /></div>}

      {error ? (
        <ErrorState error={error} retry={() => refetch()} />
      ) : isLoading ? (
        <Skeleton className="h-96 rounded-2xl" />
      ) : data && data.items.length > 0 ? (
        <div className="rounded-2xl border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>#</TableHead>
                <TableHead>Booking</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Gateway</TableHead>
                <TableHead className="text-right">Amount</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((payment) => (
                <TableRow key={payment.id}>
                  <TableCell className="font-medium">{payment.id}</TableCell>
                  <TableCell><BookingCell bookingId={payment.booking_id} /></TableCell>
                  <TableCell className="capitalize">{payment.payment_type}</TableCell>
                  <TableCell className="capitalize">{payment.gateway}{payment.method ? ` · ${payment.method}` : ''}</TableCell>
                  <TableCell className="text-right font-medium">{money(payment.amount)}</TableCell>
                  <TableCell><StatusBadge status={payment.status} /></TableCell>
                  <TableCell>
                    <div className="flex justify-end gap-1.5">
                      {payment.status === 'processing' && (
                        <>
                          <Button size="sm" variant="secondary" disabled={review.isPending} onClick={() => decide(payment, true)}>Accept</Button>
                          <Button size="sm" variant="ghost" disabled={review.isPending} onClick={() => decide(payment, false)}>Reject</Button>
                        </>
                      )}
                      {(payment.status === 'paid' || payment.status === 'partially_refunded') && (
                        <Button size="sm" variant="outline" onClick={() => setRefunding(payment)}><Undo2 className="size-3.5" /> Refund</Button>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <div className="px-4 pb-4"><Pager page={page} total={data.total} size={data.size} onPage={setPage} /></div>
        </div>
      ) : (
        <EmptyState title={view === 'attention' ? 'Nothing needs attention' : 'No payments'} text={view === 'attention' ? 'Great, every payment is settled.' : 'Payments will appear here.'} />
      )}

      <RefundDialog payment={refunding} onClose={() => setRefunding(null)} />
    </div>
  )
}
