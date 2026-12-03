import { useState } from 'react'
import { Link } from 'react-router'
import { ArrowUpRight, CalendarX2, Clock } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { EmptyState, ErrorState, PageHeader } from '@/components/common/states'
import { StatusBadge } from '@/components/common/StatusBadge'
import { useBookings, useCourt } from '@/api/hooks'
import type { Booking } from '@/api/types'
import { dayOf, money, timeOf } from '@/lib/format'
import { cn } from '@/lib/utils'

const FILTERS = [
  { value: undefined, label: 'All' },
  { value: 'pending', label: 'Awaiting payment' },
  { value: 'confirmed', label: 'Confirmed' },
  { value: 'completed', label: 'Completed' },
  { value: 'cancelled', label: 'Cancelled' },
]

function BookingRow({ booking }: { booking: Booking }) {
  const court = useCourt(booking.court_id)
  return (
    <Link
      to={`/bookings/${booking.id}`}
      className="group flex flex-col gap-4 rounded-2xl border bg-card p-5 transition-all hover:border-primary/40 hover:shadow-lg hover:shadow-primary/5 sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-center gap-4">
        <div className="grid size-14 shrink-0 place-items-center rounded-2xl bg-primary/10 text-center text-primary">
          <div>
            <p className="font-display text-xl leading-none font-bold">{new Date(booking.start_at).getDate()}</p>
            <p className="text-[10px] uppercase">{new Date(booking.start_at).toLocaleDateString('en-GB', { month: 'short' })}</p>
          </div>
        </div>
        <div>
          <p className="font-semibold">{court.data?.name ?? `Court #${booking.court_id}`}</p>
          <p className="mt-0.5 inline-flex items-center gap-1.5 text-sm text-muted-foreground">
            <Clock className="size-3.5" /> {dayOf(booking.start_at)} · {timeOf(booking.start_at)} - {timeOf(booking.end_at)}
          </p>
        </div>
      </div>
      <div className="flex items-center justify-between gap-6 sm:justify-end">
        <div className="text-right">
          <p className="font-display text-lg font-bold">{money(booking.total_price)}</p>
          <p className="text-xs text-muted-foreground">paid {money(booking.advance_paid)}</p>
        </div>
        <StatusBadge status={booking.status} />
        <ArrowUpRight className="hidden size-5 text-muted-foreground transition-colors group-hover:text-primary sm:block" />
      </div>
    </Link>
  )
}

export function MyBookingsPage() {
  const [status, setStatus] = useState<string>()
  const [page, setPage] = useState(1)
  const { data, isLoading, error, refetch } = useBookings({ status, page, size: 8 })
  const pages = data ? Math.max(1, Math.ceil(data.total / data.size)) : 1

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <PageHeader title="My bookings" text="Your upcoming and past games.">
        <Button variant="outline" render={<Link to="/refunds" />}>My refunds</Button>
        <Button render={<Link to="/courts" />}>Book a court</Button>
      </PageHeader>

      <div className="mb-6 flex flex-wrap gap-2">
        {FILTERS.map((item) => (
          <button
            key={item.label}
            onClick={() => { setStatus(item.value); setPage(1) }}
            className={cn('rounded-full border px-4 py-1.5 text-sm font-medium transition-colors', status === item.value ? 'border-primary bg-primary text-primary-foreground' : 'hover:bg-muted')}
          >
            {item.label}
          </button>
        ))}
      </div>

      {error ? (
        <ErrorState error={error} retry={() => refetch()} />
      ) : isLoading ? (
        <div className="space-y-3">{Array.from({ length: 4 }, (_, index) => <Skeleton key={index} className="h-24 rounded-2xl" />)}</div>
      ) : data && data.items.length > 0 ? (
        <>
          <div className="space-y-3">{data.items.map((booking) => <BookingRow key={booking.id} booking={booking} />)}</div>
          {pages > 1 && (
            <div className="mt-8 flex items-center justify-center gap-3">
              <Button variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
              <span className="text-sm text-muted-foreground">Page {page} of {pages}</span>
              <Button variant="outline" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</Button>
            </div>
          )}
        </>
      ) : (
        <EmptyState
          title="No bookings here yet"
          text="When you book a court it will show up here."
          action={<Button render={<Link to="/courts" />}><CalendarX2 className="size-4" /> Find a court</Button>}
        />
      )}
    </div>
  )
}
