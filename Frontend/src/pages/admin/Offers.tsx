import { useState } from 'react'
import { toast } from 'sonner'
import { Plus, Tag, Trash2, TrendingUp } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import { Switch } from '@/components/ui/switch'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { AdminHeader, Panel } from '@/components/admin/parts'
import { EmptyState, ErrorState } from '@/components/common/states'
import { ApiError } from '@/api/client'
import { useAdminCourts, usePriceAdjustmentActions, usePriceAdjustments, useVenues } from '@/api/hooks'
import { dayOf } from '@/lib/format'

const selectClass = 'h-9 w-full rounded-lg border border-input bg-transparent px-2.5 text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring'
const today = () => new Date().toISOString().slice(0, 10)
const fail = (e: unknown) => toast.error(e instanceof ApiError ? e.message : 'Something went wrong')

export function AdminOffersPage() {
  const venues = useVenues({ size: 100 })
  const [venueId, setVenueId] = useState<number | undefined>()
  const selected = venueId ?? venues.data?.items[0]?.id
  const { data, isLoading, error, refetch } = usePriceAdjustments(selected)
  const courts = useAdminCourts(selected ?? 0)
  const actions = usePriceAdjustmentActions()

  const [form, setForm] = useState({ name: '', kind: 'discount', percent: '10', from: today(), to: today(), court: '' })

  function submit(event: React.FormEvent) {
    event.preventDefault()
    if (!selected) return
    actions.create.mutate(
      {
        venue_id: selected,
        court_id: form.court ? Number(form.court) : null,
        name: form.name,
        kind: form.kind as 'discount' | 'increase',
        percent: form.percent,
        valid_from: form.from,
        valid_to: form.to,
      },
      {
        onSuccess: () => { toast.success('Saved. New bookings use this price.'); setForm({ ...form, name: '' }) },
        onError: fail,
      },
    )
  }

  const courtName = (id: number | null | undefined) =>
    id ? courts.data?.items.find((c) => c.id === id)?.name ?? `Court #${id}` : 'All courts'

  return (
    <div className="space-y-6">
      <AdminHeader
        title="Offers & price changes"
        text="Give a discount or raise the price for some dates (Eid, tournaments, quiet days). It changes the price of new bookings only."
      />

      <div className="max-w-xs">
        <Label className="mb-1.5 block">Venue</Label>
        <select className={selectClass} value={selected ?? ''} onChange={(e) => setVenueId(Number(e.target.value))}>
          {venues.data?.items.map((venue) => <option key={venue.id} value={venue.id}>{venue.name}</option>)}
        </select>
      </div>

      <Panel title="New offer or price increase" description="Slots that start on these dates get the change. Member discounts are taken after it.">
        <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <div className="sm:col-span-2 lg:col-span-1">
            <Label className="mb-1.5 block">Name</Label>
            <Input required minLength={2} maxLength={100} placeholder="Eid special" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div>
            <Label className="mb-1.5 block">Type</Label>
            <select className={selectClass} value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
              <option value="discount">Discount (price down)</option>
              <option value="increase">Increase (price up)</option>
            </select>
          </div>
          <div>
            <Label className="mb-1.5 block">Percent</Label>
            <Input required type="number" min="0.01" max={form.kind === 'discount' ? 100 : 300} step="0.01" value={form.percent} onChange={(e) => setForm({ ...form, percent: e.target.value })} />
          </div>
          <div>
            <Label className="mb-1.5 block">From</Label>
            <Input required type="date" value={form.from} onChange={(e) => setForm({ ...form, from: e.target.value })} />
          </div>
          <div>
            <Label className="mb-1.5 block">To (included)</Label>
            <Input required type="date" min={form.from} value={form.to} onChange={(e) => setForm({ ...form, to: e.target.value })} />
          </div>
          <div>
            <Label className="mb-1.5 block">Applies to</Label>
            <select className={selectClass} value={form.court} onChange={(e) => setForm({ ...form, court: e.target.value })}>
              <option value="">All courts of the venue</option>
              {courts.data?.items.map((court) => <option key={court.id} value={court.id}>{court.name}</option>)}
            </select>
          </div>
          <div className="sm:col-span-2 lg:col-span-3">
            <Button type="submit" disabled={!selected || actions.create.isPending}><Plus className="size-4" /> Add</Button>
          </div>
        </form>
      </Panel>

      {error ? (
        <ErrorState error={error} retry={() => refetch()} />
      ) : isLoading ? (
        <Skeleton className="h-48 rounded-2xl" />
      ) : data && data.items.length > 0 ? (
        <div className="rounded-2xl border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Change</TableHead>
                <TableHead>Dates</TableHead>
                <TableHead>Applies to</TableHead>
                <TableHead>Active</TableHead>
                <TableHead className="text-right">Delete</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((item) => (
                <TableRow key={item.id}>
                  <TableCell className="font-medium">{item.name}</TableCell>
                  <TableCell>
                    <span className={item.kind === 'discount' ? 'inline-flex items-center gap-1 text-success' : 'inline-flex items-center gap-1 text-destructive'}>
                      {item.kind === 'discount' ? <Tag className="size-3.5" /> : <TrendingUp className="size-3.5" />}
                      {item.kind === 'discount' ? '-' : '+'}{Number(item.percent)}%
                    </span>
                  </TableCell>
                  <TableCell>{dayOf(item.valid_from)} - {dayOf(item.valid_to)}</TableCell>
                  <TableCell>{courtName(item.court_id)}</TableCell>
                  <TableCell>
                    <Switch checked={item.is_active} onCheckedChange={(value) => actions.update.mutate({ id: item.id, is_active: value }, { onError: fail })} />
                  </TableCell>
                  <TableCell className="text-right">
                    <Button variant="ghost" size="icon" aria-label={`Delete ${item.name}`} onClick={() => actions.remove.mutate(item.id, { onError: fail })}>
                      <Trash2 className="size-4" />
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      ) : (
        <EmptyState title="No offers yet" text="Add a discount or a price increase above." />
      )}
    </div>
  )
}
