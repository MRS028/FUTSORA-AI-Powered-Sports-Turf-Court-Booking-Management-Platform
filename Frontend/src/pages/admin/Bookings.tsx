import { useMemo, useState } from 'react'
import { toast } from 'sonner'
import { Banknote, Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { AdminHeader, Chips, Pager } from '@/components/admin/parts'
import { NewBookingButton } from '@/pages/admin/NewBooking'
import { EmptyState, ErrorState } from '@/components/common/states'
import { StatusBadge } from '@/components/common/StatusBadge'
import { ApiError } from '@/api/client'
import { useBookings, useChangeStatus, useCourts, useUserNames, useOfflinePayment } from '@/api/hooks'
import type { Booking, BookingStatus } from '@/api/types'
import { dayOf, money, timeOf } from '@/lib/format'

const FILTERS: { value: string | undefined; label: string }[] = [
  { value: undefined, label: 'All' },
  { value: 'pending', label: 'Pending' },
  { value: 'confirmed', label: 'Confirmed' },
  { value: 'completed', label: 'Completed' },
  { value: 'cancelled', label: 'Cancelled' },
  { value: 'no_show', label: 'No show' },
]

// which status a booking may move to (same rules as the server's state machine)
const NEXT: Record<string, { status: BookingStatus; label: string }[]> = {
  pending: [{ status: 'confirmed', label: 'Confirm' }, { status: 'cancelled', label: 'Cancel' }],
  confirmed: [
    { status: 'completed', label: 'Complete' },
    { status: 'no_show', label: 'No show' },
    { status: 'cancelled', label: 'Cancel' },
  ],
}

const METHODS = ['cash', 'bkash', 'nagad', 'card', 'bank'] as const

export function AdminBookingsPage() {
  const [status, setStatus] = useState<string | undefined>()
  const [page, setPage] = useState(1)
  const { data, isLoading, error, refetch } = useBookings({ status, page, size: 10 })
  const courts = useCourts({ size: 100 })
  const change = useChangeStatus()
  const offline = useOfflinePayment()
  const [paying, setPaying] = useState<Booking | null>(null)
  const [amount, setAmount] = useState('')
  const [method, setMethod] = useState<(typeof METHODS)[number]>('cash')

  const userNames = useUserNames(data?.items.map((b) => b.user_id) ?? [])
  const names = userNames.data ?? new Map<number, string>()
  const courtNames = useMemo(() => new Map(courts.data?.items.map((c) => [c.id, c.name])), [courts.data])

  function move(booking: Booking, next: BookingStatus) {
    change.mutate({ id: booking.id, status: next }, {
      onSuccess: () => toast.success(`Booking #${booking.id} is now ${next.replace('_', ' ')}`),
      onError: (e) => toast.error(e instanceof ApiError ? e.message : 'Could not change the status'),
    })
  }

  function recordPayment() {
    if (!paying) return
    offline.mutate({ bookingId: paying.id, amount, method }, {
      onSuccess: () => { toast.success('Payment recorded'); setPaying(null); setAmount('') },
      onError: (e) => toast.error(e instanceof ApiError ? e.message : 'Could not record the payment'),
    })
  }

  return (
    <div>
      <AdminHeader title="Bookings" text="All bookings. Confirm, complete or cancel them and record cash payments.">
        <NewBookingButton />
      </AdminHeader>
      <div className="mb-5"><Chips value={status} options={FILTERS} onChange={(value) => { setStatus(value); setPage(1) }} /></div>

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
                <TableHead>Customer</TableHead>
                <TableHead>Court</TableHead>
                <TableHead>When</TableHead>
                <TableHead className="text-right">Total / Paid</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((booking) => (
                <TableRow key={booking.id}>
                  <TableCell className="font-medium">{booking.id}</TableCell>
                  <TableCell>{names.get(booking.user_id) ?? `User #${booking.user_id}`}</TableCell>
                  <TableCell>{courtNames.get(booking.court_id) ?? `Court #${booking.court_id}`}</TableCell>
                  <TableCell>
                    <div>{dayOf(booking.start_at)}</div>
                    <div className="text-xs text-muted-foreground">{timeOf(booking.start_at)} - {timeOf(booking.end_at)}</div>
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="font-medium">{money(booking.total_price)}</div>
                    <div className="text-xs text-muted-foreground">{money(booking.advance_paid)}</div>
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={booking.status} />
                    {booking.status === 'cancelled' && booking.cancelled_by && (
                      <div className="mt-1 text-xs text-muted-foreground">by {booking.cancelled_by === 'expired' ? 'timeout' : booking.cancelled_by}</div>
                    )}
                  </TableCell>
                  <TableCell>
                    <div className="flex flex-wrap justify-end gap-1.5">
                      {(booking.status === 'pending' || booking.status === 'confirmed') && (
                        <Button size="sm" variant="outline" onClick={() => { setPaying(booking); setAmount(String(Math.max(Number(booking.total_price) - Number(booking.advance_paid), 0))) }}>
                          <Banknote className="size-3.5" /> Payment
                        </Button>
                      )}
                      {NEXT[booking.status]?.map((item) => (
                        <Button
                          key={item.status}
                          size="sm"
                          variant={item.status === 'cancelled' || item.status === 'no_show' ? 'ghost' : 'secondary'}
                          disabled={change.isPending}
                          onClick={() => move(booking, item.status)}
                        >
                          {item.label}
                        </Button>
                      ))}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <div className="px-4 pb-4"><Pager page={page} total={data.total} size={data.size} onPage={setPage} /></div>
        </div>
      ) : (
        <EmptyState title="No bookings" text="Nothing matches this filter." />
      )}

      <Dialog open={!!paying} onOpenChange={(open) => !open && setPaying(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Record a payment</DialogTitle>
            <DialogDescription>Money taken at the venue for booking #{paying?.id}. The booking is confirmed once the advance is covered.</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-1.5">
              <Label>Amount (৳)</Label>
              <Input type="number" min={0} value={amount} onChange={(event) => setAmount(event.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label>Method</Label>
              <Chips value={method} options={METHODS.map((item) => ({ value: item, label: item }))} onChange={setMethod} />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setPaying(null)}>Close</Button>
            <Button onClick={recordPayment} disabled={offline.isPending || !Number(amount)}>
              {offline.isPending && <Loader2 className="size-4 animate-spin" />} Save payment
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
