import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { Search } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { CardGridSkeleton, CourtCard } from '@/components/common/cards'
import { EmptyState, ErrorState, PageHeader } from '@/components/common/states'
import { useCourts, useVenues } from '@/api/hooks'
import { useDebounced } from '@/hooks/useDebounced'
import { sportLabel } from '@/lib/format'
import { cn } from '@/lib/utils'

const SPORTS = ['football', 'futsal', 'cricket', 'badminton']

export function CourtsPage() {
  const [params] = useSearchParams()
  const first = params.get('sport') // /courts?sport=futsal from the sports page
  const [sport, setSport] = useState<string | undefined>(first && SPORTS.includes(first) ? first : undefined)
  const [search, setSearch] = useState('')
  const [maxPrice, setMaxPrice] = useState('')
  const [page, setPage] = useState(1)
  const debouncedSearch = useDebounced(search)
  const debouncedPrice = useDebounced(maxPrice)

  const { data, isLoading, error, refetch } = useCourts({
    sport_type: sport,
    search: debouncedSearch || undefined,
    max_price: debouncedPrice ? Number(debouncedPrice) : undefined,
    page,
    size: 9,
  })
  // venue names for the cards (one extra call instead of one per card)
  const venues = useVenues({ size: 100 })
  const venueName = (id: number) => venues.data?.items.find((venue) => venue.id === id)?.name
  const pages = data ? Math.max(1, Math.ceil(data.total / data.size)) : 1

  const reset = () => { setSport(undefined); setSearch(''); setMaxPrice(''); setPage(1) }

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <PageHeader title="Find a court" text="Filter by sport and price, then pick a time that suits you." />

      <div className="mb-8 flex flex-col gap-4 rounded-2xl border bg-card p-4 lg:flex-row lg:items-center">
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => { setSport(undefined); setPage(1) }}
            className={cn('rounded-full border px-4 py-1.5 text-sm font-medium transition-colors', !sport ? 'border-primary bg-primary text-primary-foreground' : 'hover:bg-muted')}
          >
            All sports
          </button>
          {SPORTS.map((item) => (
            <button
              key={item}
              onClick={() => { setSport(item); setPage(1) }}
              className={cn('rounded-full border px-4 py-1.5 text-sm font-medium transition-colors', sport === item ? 'border-primary bg-primary text-primary-foreground' : 'hover:bg-muted')}
            >
              {sportLabel(item)}
            </button>
          ))}
        </div>
        <div className="flex flex-1 flex-col gap-3 sm:flex-row lg:justify-end">
          <div className="relative sm:w-64">
            <Search className="absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input className="pl-9" placeholder="Search courts" value={search} onChange={(event) => { setSearch(event.target.value); setPage(1) }} />
          </div>
          <Input
            className="sm:w-40"
            type="number"
            min={0}
            placeholder="Max price ৳"
            value={maxPrice}
            onChange={(event) => { setMaxPrice(event.target.value); setPage(1) }}
          />
          {(sport || search || maxPrice) && <Button variant="ghost" onClick={reset}>Clear</Button>}
        </div>
      </div>

      {error ? (
        <ErrorState error={error} retry={() => refetch()} />
      ) : isLoading ? (
        <CardGridSkeleton />
      ) : data && data.items.length > 0 ? (
        <>
          <p className="mb-4 text-sm text-muted-foreground">{data.total} court{data.total === 1 ? '' : 's'} found</p>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((court) => <CourtCard key={court.id} court={court} venueName={venueName(court.venue_id)} />)}
          </div>
          {pages > 1 && (
            <div className="mt-8 flex items-center justify-center gap-3">
              <Button variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
              <span className="text-sm text-muted-foreground">Page {page} of {pages}</span>
              <Button variant="outline" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</Button>
            </div>
          )}
        </>
      ) : (
        <EmptyState title="No courts match" text="Try another sport or a higher price limit." action={<Button variant="outline" onClick={reset}>Clear filters</Button>} />
      )}
    </div>
  )
}
