import { Link } from 'react-router'
import { ArrowRight, MapPin } from 'lucide-react'
import { Skeleton } from '@/components/ui/skeleton'
import { Block, Cta, InfoHero } from '@/components/info/parts'
import { EmptyState, ErrorState } from '@/components/common/states'
import { useVenues } from '@/api/hooks'

export function AreasPage() {
  const venues = useVenues({ size: 100 })
  // count venues per area
  const counts = new Map<string, number>()
  for (const venue of venues.data?.items ?? []) counts.set(venue.area, (counts.get(venue.area) ?? 0) + 1)
  const areas = [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))

  return (
    <>
      <InfoHero eyebrow="Areas" title="Find a venue near you" text="Pick your area to see the venues there." />
      <Block>
        {venues.error ? (
          <ErrorState error={venues.error} retry={() => venues.refetch()} />
        ) : venues.isLoading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{Array.from({ length: 8 }, (_, i) => <Skeleton key={i} className="h-28 rounded-2xl" />)}</div>
        ) : areas.length > 0 ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {areas.map(([area, count]) => (
              <Link key={area} to={`/venues?q=${encodeURIComponent(area)}`} className="group rounded-2xl border bg-card p-5 transition-colors hover:border-primary/50">
                <MapPin className="mb-3 size-5 text-primary" />
                <h2 className="font-semibold">{area}</h2>
                <p className="mt-1 flex items-center justify-between text-sm text-muted-foreground">
                  {count} {count === 1 ? 'venue' : 'venues'}
                  <ArrowRight className="size-4 transition-transform group-hover:translate-x-1" />
                </p>
              </Link>
            ))}
          </div>
        ) : (
          <EmptyState title="No venues yet" text="Venues will show here when they are added." />
        )}
      </Block>
      <Cta title="Do not see your area?" text="Browse every venue or ask the assistant." to="/venues" label="All venues" />
    </>
  )
}
