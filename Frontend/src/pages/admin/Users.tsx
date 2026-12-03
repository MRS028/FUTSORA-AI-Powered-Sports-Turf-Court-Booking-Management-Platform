import { useState } from 'react'
import { toast } from 'sonner'
import { Loader2, Plus, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { AdminHeader, Chips, Pager, Panel } from '@/components/admin/parts'
import { EmptyState, ErrorState } from '@/components/common/states'
import { ApiError } from '@/api/client'
import {
  useAdminMemberships, useAdminUsers, useAdminVenues, useMe, useMembershipActions, useUpdateUser,
} from '@/api/hooks'
import { useDebounced } from '@/hooks/useDebounced'
import { dayOf } from '@/lib/format'

const ROLES: { value: string | undefined; label: string }[] = [
  { value: undefined, label: 'All roles' },
  { value: 'admin', label: 'Admins' },
  { value: 'staff', label: 'Staff' },
  { value: 'player', label: 'Players' },
]
const selectClass = 'h-8 rounded-lg border border-input bg-transparent px-2 text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring'
const failMessage = (e: unknown) => toast.error(e instanceof ApiError ? e.message : 'Something went wrong')

function UsersPanel() {
  const [role, setRole] = useState<string | undefined>()
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const debounced = useDebounced(search, 300)
  const { data, isLoading, error, refetch } = useAdminUsers({ role, search: debounced || undefined, page })
  const { data: me } = useMe()
  const update = useUpdateUser()

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <Input className="max-w-64" placeholder="Search name, email or phone" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1) }} />
        <Chips value={role} options={ROLES} onChange={(value) => { setRole(value); setPage(1) }} />
      </div>
      {error ? <ErrorState error={error} retry={() => refetch()} /> : isLoading ? <Skeleton className="h-80 rounded-2xl" /> : data && data.items.length > 0 ? (
        <div className="rounded-2xl border bg-card">
          <Table>
            <TableHeader><TableRow><TableHead>#</TableHead><TableHead>Name</TableHead><TableHead>Contact</TableHead><TableHead>Role</TableHead><TableHead>Joined</TableHead><TableHead>Active</TableHead></TableRow></TableHeader>
            <TableBody>
              {data.items.map((user) => {
                const itsMe = user.id === me?.id // do not let an admin lock themselves out
                return (
                  <TableRow key={user.id}>
                    <TableCell>{user.id}</TableCell>
                    <TableCell className="font-medium">{user.name}</TableCell>
                    <TableCell className="text-muted-foreground">{user.email}<br />{user.phone}</TableCell>
                    <TableCell>
                      <select
                        className={selectClass}
                        value={user.role}
                        disabled={itsMe || update.isPending}
                        onChange={(e) => update.mutate({ id: user.id, role: e.target.value as 'admin' | 'staff' | 'player' }, { onSuccess: () => toast.success('Role changed'), onError: failMessage })}
                      >
                        <option value="player">Player</option><option value="staff">Staff</option><option value="admin">Admin</option>
                      </select>
                    </TableCell>
                    <TableCell className="text-muted-foreground">{dayOf(user.created_at)}</TableCell>
                    <TableCell>
                      <Switch
                        checked={user.is_active}
                        disabled={itsMe || update.isPending}
                        onCheckedChange={(value) => update.mutate({ id: user.id, is_active: value }, { onSuccess: () => toast.success(value ? 'User enabled' : 'User disabled'), onError: failMessage })}
                      />
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
          <div className="px-4 pb-4"><Pager page={page} total={data.total} size={data.size} onPage={setPage} /></div>
        </div>
      ) : <EmptyState title="No users found" text="Try another search." />}
    </div>
  )
}

function MembershipDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { create } = useMembershipActions()
  const venues = useAdminVenues(1)
  const [form, setForm] = useState({ user_id: '', venue_id: '', discount: '10', from: '', to: '' })
  const ready = form.user_id && form.venue_id && form.from && form.to

  return (
    <Dialog open={open} onOpenChange={(value) => !value && onClose()}>
      <DialogContent>
        <DialogHeader><DialogTitle>New membership</DialogTitle><DialogDescription>A member gets this discount on bookings at the venue while the membership is valid.</DialogDescription></DialogHeader>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1.5"><Label>User id</Label><Input type="number" min={1} value={form.user_id} onChange={(e) => setForm({ ...form, user_id: e.target.value })} /></div>
          <div className="space-y-1.5">
            <Label>Venue</Label>
            <select className={`${selectClass} h-9 w-full`} value={form.venue_id} onChange={(e) => setForm({ ...form, venue_id: e.target.value })}>
              <option value="">Choose venue</option>
              {venues.data?.items.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
            </select>
          </div>
          <div className="space-y-1.5"><Label>Discount %</Label><Input type="number" min={0} max={100} value={form.discount} onChange={(e) => setForm({ ...form, discount: e.target.value })} /></div>
          <div />
          <div className="space-y-1.5"><Label>Valid from</Label><Input type="date" value={form.from} onChange={(e) => setForm({ ...form, from: e.target.value })} /></div>
          <div className="space-y-1.5"><Label>Valid to</Label><Input type="date" value={form.to} onChange={(e) => setForm({ ...form, to: e.target.value })} /></div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button
            disabled={!ready || create.isPending}
            onClick={() => create.mutate(
              { user_id: Number(form.user_id), venue_id: Number(form.venue_id), discount_percent: form.discount, valid_from: form.from, valid_to: form.to },
              { onSuccess: () => { toast.success('Membership created'); onClose() }, onError: failMessage },
            )}
          >
            {create.isPending && <Loader2 className="size-4 animate-spin" />} Create
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function MembershipsPanel() {
  const [page, setPage] = useState(1)
  const [creating, setCreating] = useState(false)
  const { data, isLoading, error, refetch } = useAdminMemberships(page)
  const { remove } = useMembershipActions()

  return (
    <Panel title="Memberships" description="Discounts for regular customers." action={<Button size="sm" onClick={() => setCreating(true)}><Plus className="size-4" /> New membership</Button>}>
      {error ? <ErrorState error={error} retry={() => refetch()} /> : isLoading ? <Skeleton className="h-40" /> : data && data.items.length > 0 ? (
        <>
          <Table>
            <TableHeader><TableRow><TableHead>User</TableHead><TableHead>Venue</TableHead><TableHead>Discount</TableHead><TableHead>Valid</TableHead><TableHead /></TableRow></TableHeader>
            <TableBody>
              {data.items.map((m) => (
                <TableRow key={m.id}>
                  <TableCell>#{m.user_id}</TableCell>
                  <TableCell>#{m.venue_id}</TableCell>
                  <TableCell>{m.discount_percent}%</TableCell>
                  <TableCell className="text-muted-foreground">{m.valid_from} to {m.valid_to}</TableCell>
                  <TableCell className="text-right">
                    <Button size="icon-sm" variant="ghost" aria-label="Delete membership" disabled={remove.isPending} onClick={() => remove.mutate(m.id, { onSuccess: () => toast.success('Membership removed'), onError: failMessage })}><Trash2 className="size-3.5" /></Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <Pager page={page} total={data.total} size={data.size} onPage={setPage} />
        </>
      ) : <EmptyState title="No memberships" text="Create one to give a customer a discount." />}
      <MembershipDialog open={creating} onClose={() => setCreating(false)} />
    </Panel>
  )
}

export function AdminUsersPage() {
  return (
    <div className="space-y-8">
      <div>
        <AdminHeader title="Users" text="Change roles, disable accounts and manage memberships." />
        <UsersPanel />
      </div>
      <MembershipsPanel />
    </div>
  )
}
