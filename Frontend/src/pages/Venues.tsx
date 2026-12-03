import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { Search } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { CardGridSkeleton, VenueCard } from '@/components/common/cards'
import { EmptyState, ErrorState, PageHeader } from '@/components/common/states'
import { useVenues } from '@/api/hooks'
import { useDebounced } from '@/hooks/useDebounced'

export function VenuesPage() {
  const [params] = useSearchParams()
  const [search, setSearch] = useState(params.get('q') ?? '') // /venues?q=Uttara from the areas page
  const [page, setPage] = useState(1)
  const debounced = useDebounced(search)
  const { data, isLoading, error, refetch } = useVenues({ search: debounced || undefined, page, size: 9 })
  const pages = data ? Math.max(1, Math.ceil(data.total / data.size)) : 1

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <PageHeader title="Venues" text="Sports complexes with courts you can book online.">
        <div className="relative w-full sm:w-72">
          <Search className="absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="pl-9"
            placeholder="Search by name or area"
            value={search}
            onChange={(event) => { setSearch(event.target.value); setPage(1) }}
          />
        </div>
      </PageHeader>

      {error ? (
        <ErrorState error={error} retry={() => refetch()} />
      ) : isLoading ? (
        <CardGridSkeleton />
      ) : data && data.items.length > 0 ? (
        <>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((venue) => <VenueCard key={venue.id} venue={venue} />)}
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
        <EmptyState title="No venues found" text="Try a different search." />
      )}
    </div>
  )
}
