import { useState } from 'react'
import { CalendarCheck, CircleDollarSign, Undo2, Wallet } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { AdminHeader, Panel, StatCard } from '@/components/admin/parts'
import { ErrorState } from '@/components/common/states'
import { StatusBadge } from '@/components/common/StatusBadge'
import { useDailyReport } from '@/api/hooks'
import { isoDate, money } from '@/lib/format'

export function DailyReportPage() {
  const [date, setDate] = useState(isoDate(new Date()))
  const { data, error, isLoading, refetch } = useDailyReport(date)

  return (
    <div>
      <AdminHeader title="Daily report" text="Bookings and money for one day.">
        <Input type="date" value={date} onChange={(event) => event.target.value && setDate(event.target.value)} className="w-44" />
      </AdminHeader>

      {error ? (
        <ErrorState error={error} retry={() => refetch()} />
      ) : isLoading || !data ? (
        <Skeleton className="h-64 rounded-2xl" />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <StatCard label="Received" value={money(data.revenue.gross)} icon={CircleDollarSign} />
            <StatCard label="Refunded" value={money(data.revenue.refunds)} icon={Undo2} tone="blue" />
            <StatCard label="Net" value={money(data.revenue.net)} icon={Wallet} tone="amber" />
          </div>
          <div className="mt-6 grid gap-6 md:grid-cols-2">
            <Panel title="Bookings by status">
              <ul className="space-y-3">
                {Object.entries(data.bookings_by_status).map(([status, count]) => (
                  <li key={status} className="flex items-center justify-between">
                    <StatusBadge status={status} />
                    <span className="font-display text-xl font-bold">{String(count)}</span>
                  </li>
                ))}
                {Object.keys(data.bookings_by_status).length === 0 && (
                  <li className="inline-flex items-center gap-2 text-sm text-muted-foreground"><CalendarCheck className="size-4" /> No bookings on this day.</li>
                )}
              </ul>
            </Panel>
            <Panel title="Payments by method">
              <ul className="space-y-3">
                {data.payments_by_method.map((row) => (
                  <li key={row.group} className="flex items-center justify-between">
                    <span className="capitalize">{row.group} <span className="text-xs text-muted-foreground">({row.count})</span></span>
                    <b>{money(row.amount)}</b>
                  </li>
                ))}
                {data.payments_by_method.length === 0 && <li className="text-sm text-muted-foreground">No payments on this day.</li>}
              </ul>
            </Panel>
          </div>
        </>
      )}
    </div>
  )
}
