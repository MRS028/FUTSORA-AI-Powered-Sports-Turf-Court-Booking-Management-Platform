import { useMemo, useState } from 'react'
import { Link, useParams } from 'react-router'
import { addDays } from 'date-fns'
import { ArrowLeft, Users } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { SportCover } from '@/components/common/cards'
import { EmptyState, ErrorState } from '@/components/common/states'
import { useCourt, usePriceRules, useSlots, useVenue } from '@/api/hooks'
import { BookingPanel } from '@/components/booking/BookingPanel'
import type { Slot } from '@/api/types'
import { clock, isoDate, money, sportLabel, timeOf } from '@/lib/format'
import { cn } from '@/lib/utils'

export function CourtDetailPage() {
  const id = Number(useParams().id)
  const court = useCourt(id)
  const venue = useVenue(court.data?.venue_id ?? 0)
  const rules = usePriceRules(id)

  const days = useMemo(() => Array.from({ length: 14 }, (_, index) => addDays(new Date(), index)), [])
  const [selected, setSelected] = useState(isoDate(days[0]))
  const slots = useSlots(id, selected)
  // chosen slots are kept as start times; they must follow each other without a gap
  const [picked, setPicked] = useState<string[]>([])

  const changeDay = (value: string) => { setSelected(value); setPicked([]) }

  function toggle(slot: Slot) {
    if (!slot.is_available || !slots.data) return
    const list = slots.data
    const index = (start: string) => list.findIndex((item) => item.start_at === start)
    if (picked.includes(slot.start_at)) {
      // only the first or the last slot can be removed, so the range stays unbroken
      const ordered = [...picked].sort((a, b) => index(a) - index(b))
      if (slot.start_at === ordered[0]) setPicked(ordered.slice(1))
      else if (slot.start_at === ordered[ordered.length - 1]) setPicked(ordered.slice(0, -1))
      else setPicked([slot.start_at])
      return
    }
    const ordered = [...picked].sort((a, b) => index(a) - index(b))
    const next = index(slot.start_at)
    const edgeBefore = ordered.length ? index(ordered[0]) : -1
    const edgeAfter = ordered.length ? index(ordered[ordered.length - 1]) : -1
    if (ordered.length && (next === edgeBefore - 1 || next === edgeAfter + 1)) {
      setPicked([...ordered, slot.start_at].sort((a, b) => index(a) - index(b)))
    } else {
      setPicked([slot.start_at])
    }
  }

  const chosen = (slots.data ?? []).filter((slot) => picked.includes(slot.start_at))

  if (court.error) return <div className="mx-auto max-w-3xl px-4 py-16"><ErrorState error={court.error} /></div>
  if (court.isLoading || !court.data) return <div className="mx-auto max-w-7xl px-4 py-10"><Skeleton className="h-96 w-full rounded-3xl" /></div>
  const data = court.data

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <Link to={venue.data ? `/venues/${venue.data.id}` : '/courts'} className="mb-6 inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="size-4" /> {venue.data?.name ?? 'Back'}
      </Link>

      <div className="grid gap-8 lg:grid-cols-3">
        <div className="min-w-0 space-y-6 lg:col-span-2">
          <div className="overflow-hidden rounded-3xl border bg-card">
            <SportCover sport={data.sport_type} image={data.image_url} className="h-44" />
            <div className="p-6 md:p-8">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h1 className="text-3xl font-bold">{data.name}</h1>
                  <div className="mt-3 flex flex-wrap items-center gap-3">
                    <Badge>{sportLabel(data.sport_type)}</Badge>
                    <span className="inline-flex items-center gap-1.5 text-sm text-muted-foreground"><Users className="size-4" /> up to {data.capacity} players</span>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-xs text-muted-foreground">Base price</p>
                  <p className="font-display text-3xl font-bold text-primary">{money(data.base_price)}</p>
                  <p className="text-xs text-muted-foreground">per slot</p>
                </div>
              </div>
            </div>
          </div>

          {/* date strip */}
          <div>
            <h2 className="mb-3 text-xl font-bold">Choose a day</h2>
            <div className="flex gap-2 overflow-x-auto pb-2">
              {days.map((day) => {
                const value = isoDate(day)
                const active = value === selected
                return (
                  <button
                    key={value}
                    onClick={() => changeDay(value)}
                    className={cn(
                      'flex min-w-16 flex-col items-center rounded-2xl border px-3 py-3 transition-all',
                      active ? 'border-primary bg-primary text-primary-foreground shadow-lg shadow-primary/20' : 'bg-card hover:border-primary/40',
                    )}
                  >
                    <span className="text-xs opacity-80">{day.toLocaleDateString('en-GB', { weekday: 'short' })}</span>
                    <span className="font-display text-xl font-bold">{day.getDate()}</span>
                    <span className="text-xs opacity-80">{day.toLocaleDateString('en-GB', { month: 'short' })}</span>
                  </button>
                )
              })}
            </div>
          </div>

          {/* slots */}
          <div>
            <h2 className="mb-3 text-xl font-bold">Available slots</h2>
            {slots.error ? (
              <ErrorState error={slots.error} retry={() => slots.refetch()} />
            ) : slots.isLoading ? (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
                {Array.from({ length: 8 }, (_, index) => <Skeleton key={index} className="h-20 rounded-2xl" />)}
              </div>
            ) : slots.data && slots.data.length > 0 ? (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
                {slots.data.map((slot) => {
                  const on = picked.includes(slot.start_at)
                  return (
                    <button
                      key={slot.start_at}
                      type="button"
                      disabled={!slot.is_available}
                      onClick={() => toggle(slot)}
                      className={cn(
                        'rounded-2xl border p-3.5 text-center transition-all',
                        on
                          ? 'border-primary bg-primary text-primary-foreground shadow-lg shadow-primary/20'
                          : slot.is_available
                            ? 'bg-card hover:-translate-y-0.5 hover:border-primary/50'
                            : 'cursor-not-allowed bg-muted/40 text-muted-foreground',
                      )}
                    >
                      <p className={cn('font-display text-lg font-semibold', !slot.is_available && 'line-through')}>
                        {timeOf(slot.start_at)}
                      </p>
                      <p className={cn('text-xs', on ? 'opacity-80' : 'text-muted-foreground')}>to {timeOf(slot.end_at)}</p>
                      <p className={cn('mt-1.5 text-sm font-semibold', slot.is_available && !on && 'text-primary')}>
                        {slot.is_available ? money(slot.price) : 'Booked'}
                      </p>
                    </button>
                  )
                })}
              </div>
            ) : (
              <EmptyState title="No slots on this day" text="The venue may be closed. Try another day." />
            )}
          </div>
        </div>

        {/* price rules */}
        <aside className="space-y-4 lg:sticky lg:top-24 lg:self-start">
          <BookingPanel courtId={id} selected={chosen} terms={venue.data?.terms} onClear={() => setPicked([])} />
          <div className="rounded-3xl border bg-card p-6">
            <h3 className="font-semibold">Pricing</h3>
            <p className="mt-1 text-xs text-muted-foreground">Prices can change by day and time of day.</p>
            <ul className="mt-4 space-y-2.5">
              {rules.data && rules.data.length > 0 ? (
                rules.data.map((rule) => (
                  <li key={rule.id} className="flex items-center justify-between rounded-xl bg-muted/50 px-3.5 py-2.5 text-sm">
                    <span>
                      <span className="font-medium capitalize">{rule.day_type}</span>
                      <span className="text-muted-foreground"> · {clock(rule.start_time)} - {clock(rule.end_time)}</span>
                    </span>
                    <span className="font-semibold">{money(rule.price)}</span>
                  </li>
                ))
              ) : (
                <li className="text-sm text-muted-foreground">One price all day: {money(data.base_price)}</li>
              )}
            </ul>
          </div>
        </aside>
      </div>
    </div>
  )
}
