import { Link, useParams } from 'react-router'
import { ArrowLeft, Check, Clock, MapPin, Phone, ScrollText, ShieldCheck, Timer, Undo2, Wallet } from 'lucide-react'
import { Skeleton } from '@/components/ui/skeleton'
import { CardGridSkeleton, CourtCard } from '@/components/common/cards'
import { EmptyState, ErrorState } from '@/components/common/states'
import { useCourts, useVenue, useVenuePolicy } from '@/api/hooks'
import { openingText } from '@/lib/format'

export function VenueDetailPage() {
  const id = Number(useParams().id)
  const venue = useVenue(id)
  const policy = useVenuePolicy(id)
  const courts = useCourts({ venue_id: id, size: 50 })

  if (venue.error) return <div className="mx-auto max-w-3xl px-4 py-16"><ErrorState error={venue.error} /></div>

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <Link to="/venues" className="mb-6 inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="size-4" /> All venues
      </Link>

      {venue.isLoading || !venue.data ? (
        <Skeleton className="h-40 w-full rounded-3xl" />
      ) : (
        <div className="relative overflow-hidden rounded-3xl border bg-card p-8 md:p-10">
          <div className="bg-grid absolute inset-0 opacity-60" />
          <div className="relative">
            <h1 className="text-3xl font-bold md:text-4xl">{venue.data.name}</h1>
            <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2 text-sm text-muted-foreground">
              <span className="inline-flex items-center gap-1.5"><MapPin className="size-4 text-primary" />{venue.data.area} · {venue.data.address}</span>
              <span className="inline-flex items-center gap-1.5">
                <Clock className="size-4 text-primary" />
                {openingText(venue.data)}
              </span>
              {venue.data.phone && (
                <a href={`tel:${venue.data.phone}`} className="inline-flex items-center gap-1.5 hover:text-foreground">
                  <Phone className="size-4 text-primary" />{venue.data.phone}
                </a>
              )}
            </div>
            {venue.data.description && <p className="mt-5 max-w-2xl text-sm leading-relaxed">{venue.data.description}</p>}
            {venue.data.facilities && venue.data.facilities.length > 0 && (
              <ul className="mt-5 flex flex-wrap gap-2">
                {venue.data.facilities.map((item) => (
                  <li key={item} className="inline-flex items-center gap-1 rounded-full border bg-background/70 px-3 py-1 text-xs">
                    <Check className="size-3 text-primary" />{item}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}

      {policy.data && (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { icon: Wallet, label: 'Advance to pay', value: `${Number(policy.data.advance_percent)}%` },
            { icon: Undo2, label: 'Refund if cancelled in time', value: `${Number(policy.data.refund_percent)}%` },
            { icon: ShieldCheck, label: 'Free cancellation before', value: `${policy.data.cancellation_window_hours} hours` },
            { icon: Timer, label: 'Slot held for', value: `${policy.data.hold_minutes} minutes` },
          ].map(({ icon: Icon, label, value }) => (
            <div key={label} className="flex items-center gap-4 rounded-2xl border bg-card p-4">
              <div className="grid size-11 place-items-center rounded-xl bg-primary/10 text-primary"><Icon className="size-5" /></div>
              <div>
                <p className="font-display text-xl font-bold">{value}</p>
                <p className="text-xs text-muted-foreground">{label}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {venue.data?.terms && (
        <details className="mt-6 rounded-2xl border bg-card p-5">
          <summary className="flex cursor-pointer items-center gap-2 font-semibold"><ScrollText className="size-4 text-primary" /> Terms and conditions</summary>
          <p className="mt-3 text-sm leading-relaxed whitespace-pre-line text-muted-foreground">{venue.data.terms}</p>
        </details>
      )}

      <h2 className="mt-12 mb-6 text-2xl font-bold">Courts</h2>
      {courts.error ? (
        <ErrorState error={courts.error} />
      ) : courts.isLoading ? (
        <CardGridSkeleton count={3} />
      ) : courts.data && courts.data.items.length > 0 ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {courts.data.items.map((court) => <CourtCard key={court.id} court={court} />)}
        </div>
      ) : (
        <EmptyState title="No courts yet" text="This venue has not added courts." />
      )}
    </div>
  )
}
