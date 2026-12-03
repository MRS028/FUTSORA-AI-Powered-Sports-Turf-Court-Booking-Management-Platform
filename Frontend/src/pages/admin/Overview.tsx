import { useMemo, useState } from 'react'
import { Navigate } from 'react-router'
import { format, subDays } from 'date-fns'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { CalendarCheck, CircleDollarSign, Gauge, Hourglass, TrendingUp, Undo2 } from 'lucide-react'
import { Skeleton } from '@/components/ui/skeleton'
import { AdminHeader, Chips, Panel, StatCard } from '@/components/admin/parts'
import { StatusBadge } from '@/components/common/StatusBadge'
import { ErrorState } from '@/components/common/states'
import {
  useBookingReport, useCourtSummary, useMe, useOverview, useRecentActivities, useRevenue,
} from '@/api/hooks'
import { dayOf, isoDate, money, timeOf } from '@/lib/format'

const RANGES = [
  { value: '7', label: '7 days' },
  { value: '30', label: '30 days' },
  { value: '90', label: '90 days' },
]

const STATUS_COLOR: Record<string, string> = {
  confirmed: 'var(--chart-1)',
  completed: 'var(--chart-2)',
  pending: 'var(--chart-3)',
  cancelled: 'var(--muted-foreground)',
  no_show: 'var(--chart-5)',
}

const tooltipStyle = {
  background: 'var(--popover)',
  border: '1px solid var(--border)',
  borderRadius: 12,
  color: 'var(--popover-foreground)',
  fontSize: 12,
}

export function OverviewPage() {
  const [days, setDays] = useState<string | undefined>('30')
  const range = useMemo(() => {
    const today = new Date()
    return { date_from: isoDate(subDays(today, Number(days) - 1)), date_to: isoDate(today) }
  }, [days])

  const { data: me } = useMe()
  const overview = useOverview()
  const revenue = useRevenue(range)
  const bookings = useBookingReport(range)
  const courts = useCourtSummary(range)
  const recent = useRecentActivities()

  // staff have no dashboard numbers, their start page is the bookings list
  if (me && me.role !== 'admin') return <Navigate to="/admin/bookings" replace />
  if (overview.error) return <ErrorState error={overview.error} retry={() => overview.refetch()} />
  const o = overview.data

  const revenueData = (revenue.data?.by_date ?? []).map((day) => ({
    date: format(new Date(day.date), 'd MMM'),
    Gross: Number(day.gross),
    Net: Number(day.net),
  }))
  const statusData = Object.entries(bookings.data?.by_status ?? {})
    .filter(([, count]) => Number(count) > 0)
    .map(([name, value]) => ({ name, value: Number(value) }))
  const courtData = (courts.data ?? []).map((court) => ({
    name: court.court_name,
    Utilization: Number(court.utilization_percent),
  }))

  return (
    <div>
      <AdminHeader title="Overview" text="How the venue is doing.">
        <Chips value={days} options={RANGES} onChange={setDays} />
      </AdminHeader>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {!o ? (
          Array.from({ length: 4 }, (_, index) => <Skeleton key={index} className="h-32 rounded-2xl" />)
        ) : (
          <>
            <StatCard label="Revenue today" value={money(o.todays_revenue.net)} hint={`${money(o.todays_revenue.gross)} received`} icon={CircleDollarSign} />
            <StatCard label="Revenue this month" value={money(o.monthly_revenue.net)} hint={`${money(o.monthly_revenue.refunds)} refunded`} icon={TrendingUp} tone="blue" />
            <StatCard label="Bookings today" value={String(o.todays_bookings)} hint={`${o.total_bookings} in total`} icon={CalendarCheck} />
            <StatCard label="Court utilization" value={`${Number(o.utilization_percent_last_30_days)}%`} hint="last 30 days" icon={Gauge} tone="amber" />
            <StatCard label="Pending bookings" value={String(o.pending_bookings)} hint="waiting for the advance" icon={Hourglass} tone="amber" />
            <StatCard label="Successful payments" value={String(o.successful_payments)} hint={`${o.pending_payments} pending`} icon={CircleDollarSign} />
            <StatCard label="Failed payments" value={String(o.failed_payments)} icon={CircleDollarSign} tone="red" />
            <StatCard label="Refunded" value={money(o.refunded_amount)} hint={`${o.refunded_count} refunds`} icon={Undo2} tone="blue" />
          </>
        )}
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-3">
        <Panel title="Revenue" description="Gross is money received, net is after refunds" className="xl:col-span-2">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={revenueData} margin={{ left: -12, right: 8, top: 8 }}>
                <defs>
                  <linearGradient id="gross" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="var(--chart-1)" stopOpacity={0.45} />
                    <stop offset="100%" stopColor="var(--chart-1)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                <XAxis dataKey="date" tickLine={false} axisLine={false} fontSize={11} stroke="var(--muted-foreground)" minTickGap={24} />
                <YAxis tickLine={false} axisLine={false} fontSize={11} stroke="var(--muted-foreground)" />
                <Tooltip contentStyle={tooltipStyle} formatter={(value) => money(Number(value))} />
                <Area type="monotone" dataKey="Gross" stroke="var(--chart-1)" strokeWidth={2.5} fill="url(#gross)" />
                <Area type="monotone" dataKey="Net" stroke="var(--chart-2)" strokeWidth={2} fill="transparent" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          {revenue.data && (
            <p className="mt-3 text-sm text-muted-foreground">
              Total in range: <b className="text-foreground">{money(revenue.data.total.net)}</b> net
              ({money(revenue.data.total.gross)} gross, {money(revenue.data.total.refunds)} refunds)
            </p>
          )}
        </Panel>

        <Panel title="Bookings by status" description={`${bookings.data?.total ?? 0} bookings in range`}>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={statusData} dataKey="value" nameKey="name" innerRadius={52} outerRadius={82} paddingAngle={3} strokeWidth={0}>
                  {statusData.map((entry) => <Cell key={entry.name} fill={STATUS_COLOR[entry.name] ?? 'var(--chart-4)'} />)}
                </Pie>
                <Tooltip contentStyle={tooltipStyle} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <ul className="mt-2 space-y-1.5 text-sm">
            {statusData.map((entry) => (
              <li key={entry.name} className="flex items-center justify-between">
                <span className="inline-flex items-center gap-2 capitalize">
                  <span className="size-2.5 rounded-full" style={{ background: STATUS_COLOR[entry.name] ?? 'var(--chart-4)' }} />
                  {entry.name.replace('_', ' ')}
                </span>
                <b>{entry.value}</b>
              </li>
            ))}
            {statusData.length === 0 && <li className="text-muted-foreground">No bookings in this range.</li>}
          </ul>
        </Panel>

        <Panel title="Court utilization" description="Booked hours divided by opening hours" className="xl:col-span-2">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={courtData} layout="vertical" margin={{ left: 8, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal={false} />
                <XAxis type="number" domain={[0, 100]} unit="%" tickLine={false} axisLine={false} fontSize={11} stroke="var(--muted-foreground)" />
                <YAxis type="category" dataKey="name" width={110} tickLine={false} axisLine={false} fontSize={12} stroke="var(--muted-foreground)" />
                <Tooltip contentStyle={tooltipStyle} formatter={(value) => `${value}%`} cursor={{ fill: 'var(--muted)', opacity: 0.4 }} />
                <Bar dataKey="Utilization" fill="var(--chart-1)" radius={[0, 8, 8, 0]} barSize={18} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel title="Recent bookings">
          <ul className="space-y-3">
            {recent.data?.bookings.map((booking) => (
              <li key={booking.id} className="flex items-center justify-between gap-3 text-sm">
                <div className="min-w-0">
                  <p className="truncate font-medium">{booking.customer_name}</p>
                  <p className="truncate text-xs text-muted-foreground">{booking.court_name} · {dayOf(booking.start_at)} {timeOf(booking.start_at)}</p>
                </div>
                <StatusBadge status={booking.status} />
              </li>
            ))}
            {recent.data && recent.data.bookings.length === 0 && <li className="text-sm text-muted-foreground">Nothing yet.</li>}
          </ul>
        </Panel>
      </div>
    </div>
  )
}
