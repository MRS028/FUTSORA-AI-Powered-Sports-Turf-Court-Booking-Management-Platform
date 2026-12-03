import { useState } from 'react'
import { Link } from 'react-router'
import { Banknote, Clock, XCircle } from 'lucide-react'
import { Skeleton } from '@/components/ui/skeleton'
import { EmptyState, ErrorState } from '@/components/common/states'
import { StatusBadge } from '@/components/common/StatusBadge'
import { Pager } from '@/components/admin/parts'
import { useMyRefundSummary, useMyRefunds } from '@/api/hooks'
import type { MyRefund } from '@/api/types'
import { cn } from '@/lib/utils'
import { dayOf, money, timeOf } from '@/lib/format'

const FILTERS: { value: string | undefined; label: string }[] = [
  { value: undefined, label: 'All' },
  { value: 'processing', label: 'On its way' },
  { value: 'refunded', label: 'Completed' },
  { value: 'failed', label: 'Failed' },
]

// what each state means for the customer, in plain words
const MEANING: Record<string, string> = {
  requested: 'The refund was requested. It has not reached the bank yet.',
  processing: 'Sent to the bank. It can take a few working days to reach you.',
  refunded: 'The money was returned to you.',
  failed: 'The refund did not go through. The venue will contact you.',
}

function Stat({ icon: Icon, label, value, tone }: { icon: typeof Banknote; label: string; value: string; tone: string }) {
  return (
    <div className="rounded-2xl border bg-card p-4">
      <div className={cn('mb-2 grid size-9 place-items-center rounded-xl', tone)}><Icon className="size-4" /></div>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="font-display text-xl font-bold">{value}</p>
    </div>
  )
}

function RefundCard({ refund }: { refund: MyRefund }) {
  return (
    <article className="rounded-2xl border bg-card p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="font-display text-xl font-bold">{money(refund.amount)}</p>
          <p className="text-xs text-muted-foreground">of {money(refund.payment_amount)} paid{refund.payment_method ? ` by ${refund.payment_method}` : ''}</p>
        </div>
        <StatusBadge status={refund.status} />
      </div>
      <p className="mt-3 text-sm text-muted-foreground">{MEANING[refund.status] ?? ''}</p>
      <dl className="mt-4 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
        <div><dt className="text-xs text-muted-foreground">Booking</dt><dd><Link to={`/bookings/${refund.booking_id}`} className="font-medium text-primary hover:underline">#{refund.booking_id}</Link> · {refund.court}, {refund.venue}</dd></div>
        <div><dt className="text-xs text-muted-foreground">Game time</dt><dd>{dayOf(refund.start_at)} {timeOf(refund.start_at)}</dd></div>
        <div><dt className="text-xs text-muted-foreground">Reason</dt><dd className="break-words">{refund.reason}</dd></div>
        <div><dt className="text-xs text-muted-foreground">Requested / updated</dt><dd>{dayOf(refund.created_at)} {timeOf(refund.created_at)}{refund.updated_at !== refund.created_at ? ` · ${dayOf(refund.updated_at)} ${timeOf(refund.updated_at)}` : ''}</dd></div>
        <div className="sm:col-span-2"><dt className="text-xs text-muted-foreground">Reference (quote this if you contact the venue)</dt><dd className="font-mono text-xs break-all">{refund.refund_transaction_id}</dd></div>
      </dl>
    </article>
  )
}

export function MyRefundsPage() {
  const [status, setStatus] = useState<string | undefined>()
  const [page, setPage] = useState(1)
  const list = useMyRefunds({ status, page, size: 8 })
  const summary = useMyRefundSummary().data

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <h1 className="font-display text-3xl font-bold">My refunds</h1>
      <p className="mt-1 text-sm text-muted-foreground">Money returned for bookings you cancelled. A refund goes back to the way you paid.</p>

      {summary && (
        <div className="mt-6 grid grid-cols-3 gap-3">
          <Stat icon={Banknote} label="Returned to you" value={money(summary.refunded)} tone="bg-success/15 text-success" />
          <Stat icon={Clock} label="On its way" value={money(summary.in_progress)} tone="bg-warning/15 text-warning" />
          <Stat icon={XCircle} label="Failed" value={String(summary.failed)} tone="bg-destructive/10 text-destructive" />
        </div>
      )}

      <div className="mt-6 mb-5 flex flex-wrap gap-2">
        {FILTERS.map((item) => (
          <button
            key={item.label}
            type="button"
            onClick={() => { setStatus(item.value); setPage(1) }}
            className={cn('rounded-full border px-4 py-1.5 text-sm font-medium transition-colors', status === item.value ? 'border-primary bg-primary text-primary-foreground' : 'hover:bg-muted')}
          >
            {item.label}
          </button>
        ))}
      </div>

      {list.error ? (
        <ErrorState error={list.error} retry={() => list.refetch()} />
      ) : list.isLoading ? (
        <Skeleton className="h-72 rounded-2xl" />
      ) : list.data && list.data.items.length > 0 ? (
        <div className="space-y-3">
          {list.data.items.map((refund) => <RefundCard key={refund.id} refund={refund} />)}
          <Pager page={page} total={list.data.total} size={list.data.size} onPage={setPage} />
        </div>
      ) : (
        <EmptyState title="No refunds" text="When a cancelled booking is refunded, it will show up here." />
      )}
    </div>
  )
}
