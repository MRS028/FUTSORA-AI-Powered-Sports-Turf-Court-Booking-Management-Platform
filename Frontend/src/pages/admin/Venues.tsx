import { useState } from 'react'
import { toast } from 'sonner'
import { Loader2, MapPin, Plus, Pencil, Trash2, Tags } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { AdminHeader, Pager, Panel } from '@/components/admin/parts'
import { ImageField } from '@/components/admin/ImageField'
import { EmptyState, ErrorState } from '@/components/common/states'
import { Badge } from '@/components/ui/badge'
import { ApiError } from '@/api/client'
import { useAdminCourts, useAdminVenues, useCatalogActions, usePriceRules, useVenuePolicy } from '@/api/hooks'
import type { Court, Venue } from '@/api/types'
import { money, sportLabel } from '@/lib/format'

const SPORTS = ['football', 'futsal', 'cricket', 'badminton']
const selectClass = 'h-9 w-full rounded-lg border border-input bg-transparent px-3 text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring'

// the API wants HH:MM:SS but <input type="time"> gives HH:MM
const withSeconds = (value: string) => (value.length === 5 ? `${value}:00` : value)
const hhmm = (value: string) => value.slice(0, 5)
const failMessage = (e: unknown) => toast.error(e instanceof ApiError ? e.message : 'Something went wrong')

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return <div className="space-y-1.5"><Label>{label}</Label>{children}</div>
}

// ---------- venue create / edit ----------
function VenueDialog({ venue, open, onClose }: { venue: Venue | null; open: boolean; onClose: () => void }) {
  const { createVenue, updateVenue } = useCatalogActions()
  const BLANK = { name: '', area: '', address: '', open: '00:00', close: '00:00', slot: 90, image: '', all_day: true, phone: '', description: '', facilities: '', terms: '' }
  const [form, setForm] = useState(BLANK)
  const [seen, setSeen] = useState<string>('')

  // fill the form when the dialog opens for another venue
  const key = open ? `${venue?.id ?? 'new'}` : ''
  if (key !== seen) {
    setSeen(key)
    if (open) {
      setForm(venue
        ? {
            name: venue.name, area: venue.area, address: venue.address, open: hhmm(venue.open_time), close: hhmm(venue.close_time), slot: venue.slot_minutes,
            image: venue.image_url ?? '', all_day: !!venue.open_24_hours, phone: venue.phone ?? '', description: venue.description ?? '',
            facilities: (venue.facilities ?? []).join(', '), terms: venue.terms ?? '',
          }
        : BLANK)
    }
  }

  // closing earlier than opening means the next day, 00:00 = midnight
  const minutes = (value: string) => Number(value.slice(0, 2)) * 60 + Number(value.slice(3, 5))
  const openMinutes = form.all_day ? 1440 : (minutes(form.close) - minutes(form.open) + 1440) % 1440 || 1440
  const wholeSlots = openMinutes % 90 === 0 && (form.all_day || form.open !== form.close)

  const busy = createVenue.isPending || updateVenue.isPending
  function save() {
    // 24 hours is stored as 00:00 - 00:00
    const open = form.all_day ? '00:00' : form.open
    const close = form.all_day ? '00:00' : form.close
    const body = {
      name: form.name.trim(), area: form.area.trim(), address: form.address.trim(), open_time: withSeconds(open), close_time: withSeconds(close),
      slot_minutes: 90, image_url: form.image, phone: form.phone.trim(), description: form.description.trim(), terms: form.terms.trim(),
      facilities: form.facilities.split(',').map((item) => item.trim()).filter(Boolean),
    }
    const options = { onSuccess: () => { toast.success('Venue saved'); onClose() }, onError: failMessage }
    if (venue) updateVenue.mutate({ id: venue.id, ...body }, options)
    else createVenue.mutate(body, options)
  }

  return (
    <Dialog open={open} onOpenChange={(value) => !value && onClose()}>
      <DialogContent>
        <DialogHeader><DialogTitle>{venue ? 'Edit venue' : 'New venue'}</DialogTitle><DialogDescription>Opening hours decide which slots customers can book.</DialogDescription></DialogHeader>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Name"><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
          <Field label="Area"><Input value={form.area} onChange={(e) => setForm({ ...form, area: e.target.value })} /></Field>
          <div className="sm:col-span-2"><Field label="Address"><Input value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} /></Field></div>
          <div className="sm:col-span-2"><ImageField value={form.image} onChange={(image) => setForm({ ...form, image })} /></div>
          <label className="flex items-center gap-2 text-sm sm:col-span-2">
            <Switch checked={form.all_day} onCheckedChange={(value) => setForm({ ...form, all_day: value })} /> Open 24 hours, every day (turn off to set opening hours)
          </label>
          {!form.all_day && (
            <>
              <Field label="Opens"><Input type="time" value={form.open} onChange={(e) => setForm({ ...form, open: e.target.value })} /></Field>
              <Field label="Closes"><Input type="time" value={form.close} onChange={(e) => setForm({ ...form, close: e.target.value })} /></Field>
            </>
          )}
          <Field label="Slot length (minutes)"><Input value={90} disabled readOnly /></Field>
          <Field label="Phone"><Input type="tel" placeholder="01XXXXXXXXX" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></Field>
          <Field label="Facilities (comma separated)"><Input placeholder="Parking, Floodlights, Washroom" value={form.facilities} onChange={(e) => setForm({ ...form, facilities: e.target.value })} /></Field>
          <div className="sm:col-span-2"><Field label="Description"><Textarea rows={2} maxLength={1000} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field></div>
          <div className="sm:col-span-2"><Field label="Terms and conditions (customers see this before booking)"><Textarea rows={5} maxLength={4000} value={form.terms} onChange={(e) => setForm({ ...form, terms: e.target.value })} /></Field></div>
          {!wholeSlots && <p className="text-xs text-destructive sm:col-span-2">Opening hours must be a whole number of 90 minute slots (for example 6 hours = 4 slots).</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={save} disabled={busy || !wholeSlots || !form.name.trim() || !form.area.trim() || !form.address.trim()}>
            {busy && <Loader2 className="size-4 animate-spin" />} Save
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ---------- cancellation / advance policy ----------
function PolicyPanel({ venueId }: { venueId: number }) {
  const { data, error } = useVenuePolicy(venueId)
  const { savePolicy } = useCatalogActions()
  const [form, setForm] = useState<{ advance: string; window: number; refund: string; hold: number } | null>(null)
  const [loadedFor, setLoadedFor] = useState(0)

  if (data && loadedFor !== venueId) {
    setLoadedFor(venueId)
    setForm({ advance: data.advance_percent, window: data.cancellation_window_hours, refund: data.refund_percent, hold: data.hold_minutes })
  }
  const current = form ?? { advance: '30', window: 24, refund: '80', hold: 15 }
  const noPolicyYet = !!error && !data

  return (
    <Panel title="Booking policy" description={noPolicyYet ? 'No policy yet, fill it to create one.' : 'Advance payment, cancellation and refund rules.'}>
      <div className="grid gap-3 sm:grid-cols-4">
        <Field label="Advance %"><Input type="number" value={current.advance} onChange={(e) => setForm({ ...current, advance: e.target.value })} /></Field>
        <Field label="Refund %"><Input type="number" value={current.refund} onChange={(e) => setForm({ ...current, refund: e.target.value })} /></Field>
        <Field label="Free cancel window (hours)"><Input type="number" value={current.window} onChange={(e) => setForm({ ...current, window: Number(e.target.value) })} /></Field>
        <Field label="Hold time (minutes)"><Input type="number" value={current.hold} onChange={(e) => setForm({ ...current, hold: Number(e.target.value) })} /></Field>
      </div>
      <Button
        className="mt-4"
        disabled={savePolicy.isPending}
        onClick={() => savePolicy.mutate(
          { id: venueId, advance_percent: current.advance, cancellation_window_hours: current.window, refund_percent: current.refund, hold_minutes: current.hold },
          { onSuccess: () => toast.success('Policy saved'), onError: failMessage },
        )}
      >
        {savePolicy.isPending && <Loader2 className="size-4 animate-spin" />} Save policy
      </Button>
    </Panel>
  )
}

// ---------- court create / edit ----------
function CourtDialog({ venueId, court, open, onClose }: { venueId: number; court: Court | null; open: boolean; onClose: () => void }) {
  const { createCourt, updateCourt } = useCatalogActions()
  const [form, setForm] = useState({ name: '', sport: 'futsal', capacity: 10, price: '1500', active: true, image: '' })
  const [seen, setSeen] = useState('')
  const key = open ? `${court?.id ?? 'new'}` : ''
  if (key !== seen) {
    setSeen(key)
    if (open) {
      setForm(court
        ? { name: court.name, sport: court.sport_type, capacity: court.capacity, price: String(court.base_price), active: court.is_active, image: court.image_url ?? '' }
        : { name: '', sport: 'futsal', capacity: 10, price: '1500', active: true, image: '' })
    }
  }
  const busy = createCourt.isPending || updateCourt.isPending

  function save() {
    const options = { onSuccess: () => { toast.success('Court saved'); onClose() }, onError: failMessage }
    const sport = form.sport as Court['sport_type']
    if (court) updateCourt.mutate({ id: court.id, name: form.name.trim(), sport_type: sport, capacity: form.capacity, base_price: form.price, is_active: form.active, image_url: form.image }, options)
    else createCourt.mutate({ venue_id: venueId, name: form.name.trim(), sport_type: sport, capacity: form.capacity, base_price: form.price, ...(form.image ? { image_url: form.image } : {}) }, options)
  }

  return (
    <Dialog open={open} onOpenChange={(value) => !value && onClose()}>
      <DialogContent>
        <DialogHeader><DialogTitle>{court ? 'Edit court' : 'New court'}</DialogTitle><DialogDescription>Base price is used when no price rule matches the slot.</DialogDescription></DialogHeader>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Name"><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
          <Field label="Sport">
            <select className={selectClass} value={form.sport} onChange={(e) => setForm({ ...form, sport: e.target.value })}>
              {SPORTS.map((s) => <option key={s} value={s}>{sportLabel(s)}</option>)}
            </select>
          </Field>
          <Field label="Players (capacity)"><Input type="number" min={1} value={form.capacity} onChange={(e) => setForm({ ...form, capacity: Number(e.target.value) })} /></Field>
          <Field label="Base price per slot (৳)"><Input type="number" min={0} value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} /></Field>
          <div className="sm:col-span-2"><ImageField value={form.image} onChange={(image) => setForm({ ...form, image })} /></div>
          {court && (
            <label className="flex items-center gap-2 text-sm sm:col-span-2"><Switch checked={form.active} onCheckedChange={(value) => setForm({ ...form, active: value })} /> Court is active</label>
          )}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={save} disabled={busy || !form.name.trim()}>{busy && <Loader2 className="size-4 animate-spin" />} Save</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ---------- price rules of one court ----------
function RulesDialog({ court, onClose }: { court: Court | null; onClose: () => void }) {
  const { data, isLoading } = usePriceRules(court?.id ?? 0)
  const { createRule, deleteRule } = useCatalogActions()
  const [form, setForm] = useState({ day: 'weekday', start: '18:00', end: '22:00', price: '2000' })

  function add() {
    if (!court) return
    createRule.mutate(
      { courtId: court.id, day_type: form.day as 'weekday' | 'weekend', start_time: withSeconds(form.start), end_time: withSeconds(form.end), price: form.price },
      { onSuccess: () => toast.success('Price rule added'), onError: failMessage },
    )
  }

  return (
    <Dialog open={!!court} onOpenChange={(value) => !value && onClose()}>
      <DialogContent className="sm:max-w-xl">
        <DialogHeader><DialogTitle>Price rules, {court?.name}</DialogTitle><DialogDescription>Peak hours and weekends can cost more than the base price {money(court?.base_price)}.</DialogDescription></DialogHeader>
        {isLoading ? <Skeleton className="h-24" /> : data && data.length > 0 ? (
          <div className="space-y-2">
            {data.map((rule) => (
              <div key={rule.id} className="flex items-center justify-between rounded-xl bg-muted/50 px-3 py-2 text-sm">
                <span className="capitalize">{rule.day_type} · {hhmm(rule.start_time)} - {hhmm(rule.end_time)}</span>
                <span className="flex items-center gap-2 font-medium">
                  {money(rule.price)}
                  <Button size="icon-sm" variant="ghost" aria-label="Delete rule" disabled={deleteRule.isPending} onClick={() => deleteRule.mutate(rule.id, { onError: failMessage })}><Trash2 className="size-3.5" /></Button>
                </span>
              </div>
            ))}
          </div>
        ) : <p className="text-sm text-muted-foreground">No rules, the base price is used all day.</p>}
        <div className="grid gap-3 border-t pt-4 sm:grid-cols-4">
          <Field label="Day">
            <select className={selectClass} value={form.day} onChange={(e) => setForm({ ...form, day: e.target.value })}>
              <option value="weekday">Weekday</option><option value="weekend">Weekend</option>
            </select>
          </Field>
          <Field label="From"><Input type="time" value={form.start} onChange={(e) => setForm({ ...form, start: e.target.value })} /></Field>
          <Field label="To"><Input type="time" value={form.end} onChange={(e) => setForm({ ...form, end: e.target.value })} /></Field>
          <Field label="Price (৳)"><Input type="number" min={0} value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} /></Field>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Close</Button>
          <Button onClick={add} disabled={createRule.isPending}>{createRule.isPending && <Loader2 className="size-4 animate-spin" />} Add rule</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ---------- courts of the selected venue ----------
function CourtsPanel({ venue }: { venue: Venue }) {
  const { data, isLoading } = useAdminCourts(venue.id)
  const [editing, setEditing] = useState<Court | null>(null)
  const [creating, setCreating] = useState(false)
  const [rulesFor, setRulesFor] = useState<Court | null>(null)

  return (
    <Panel
      title={`Courts at ${venue.name}`}
      action={<Button size="sm" onClick={() => setCreating(true)}><Plus className="size-4" /> Add court</Button>}
    >
      {isLoading ? <Skeleton className="h-32" /> : data && data.items.length > 0 ? (
        <Table>
          <TableHeader><TableRow><TableHead>Court</TableHead><TableHead>Sport</TableHead><TableHead>Players</TableHead><TableHead className="text-right">Base price</TableHead><TableHead>Status</TableHead><TableHead className="text-right">Actions</TableHead></TableRow></TableHeader>
          <TableBody>
            {data.items.map((court) => (
              <TableRow key={court.id}>
                <TableCell className="font-medium">{court.name}</TableCell>
                <TableCell>{sportLabel(court.sport_type)}</TableCell>
                <TableCell>{court.capacity}</TableCell>
                <TableCell className="text-right">{money(court.base_price)}</TableCell>
                <TableCell><Badge variant={court.is_active ? 'secondary' : 'outline'}>{court.is_active ? 'Active' : 'Inactive'}</Badge></TableCell>
                <TableCell>
                  <div className="flex justify-end gap-1.5">
                    <Button size="sm" variant="outline" onClick={() => setRulesFor(court)}><Tags className="size-3.5" /> Prices</Button>
                    <Button size="sm" variant="ghost" onClick={() => setEditing(court)}><Pencil className="size-3.5" /> Edit</Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <EmptyState title="No courts yet" text="Add the first court of this venue." />}
      <CourtDialog venueId={venue.id} court={editing} open={creating || !!editing} onClose={() => { setCreating(false); setEditing(null) }} />
      <RulesDialog court={rulesFor} onClose={() => setRulesFor(null)} />
    </Panel>
  )
}

export function AdminVenuesPage() {
  const [page, setPage] = useState(1)
  const { data, isLoading, error, refetch } = useAdminVenues(page)
  const { updateVenue } = useCatalogActions()
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [editing, setEditing] = useState<Venue | null>(null)
  const [creating, setCreating] = useState(false)

  const selected = data?.items.find((v) => v.id === selectedId) ?? data?.items[0]

  return (
    <div>
      <AdminHeader title="Venues & courts" text="Manage venues, their courts, prices and booking policy.">
        <Button onClick={() => setCreating(true)}><Plus className="size-4" /> New venue</Button>
      </AdminHeader>

      {error ? <ErrorState error={error} retry={() => refetch()} /> : isLoading ? <Skeleton className="h-60 rounded-2xl" /> : data && data.items.length > 0 ? (
        <div className="space-y-6">
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {data.items.map((venue) => (
              <div
                key={venue.id}
                className={`rounded-2xl border bg-card p-4 transition ${selected?.id === venue.id ? 'border-primary ring-1 ring-primary/40' : 'hover:border-primary/40'}`}
              >
                <button className="block w-full text-left" onClick={() => setSelectedId(venue.id)}>
                  <p className="font-display text-lg font-bold">{venue.name}</p>
                  <p className="mt-1 flex items-center gap-1 text-sm text-muted-foreground"><MapPin className="size-3.5" /> {venue.area}</p>
                  <p className="mt-1 text-xs text-muted-foreground">{venue.open_24_hours ? 'Open 24 hours' : `${hhmm(venue.open_time)} - ${hhmm(venue.close_time)}`} · {venue.slot_minutes} min slots</p>
                </button>
                <div className="mt-3 flex items-center justify-between">
                  <label className="flex items-center gap-2 text-xs text-muted-foreground">
                    <Switch
                      checked={venue.is_active}
                      onCheckedChange={(value) => updateVenue.mutate({ id: venue.id, is_active: value }, { onError: failMessage })}
                    />
                    {venue.is_active ? 'Active' : 'Hidden'}
                  </label>
                  <Button size="sm" variant="ghost" onClick={() => setEditing(venue)}><Pencil className="size-3.5" /> Edit</Button>
                </div>
              </div>
            ))}
          </div>
          <Pager page={page} total={data.total} size={data.size} onPage={setPage} />
          {selected && (
            <>
              <PolicyPanel key={selected.id} venueId={selected.id} />
              <CourtsPanel venue={selected} />
            </>
          )}
        </div>
      ) : <EmptyState title="No venues" text="Create your first venue to start taking bookings." />}

      <VenueDialog venue={editing} open={creating || !!editing} onClose={() => { setCreating(false); setEditing(null) }} />
    </div>
  )
}
