import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'
import { BadgePercent, Camera, KeyRound, Loader2, Mail, Phone, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { PasswordInput } from '@/components/ui/password-input'
import { Skeleton } from '@/components/ui/skeleton'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { StatusBadge } from '@/components/common/StatusBadge'
import { EmptyState } from '@/components/common/states'
import { ApiError } from '@/api/client'
import {
  useChangePassword, useMe, useMyMemberships, usePaymentHistory, useUpdateProfile, useUploadAvatar, useVenue,
} from '@/api/hooks'
import type { Membership, User } from '@/api/types'
import { money } from '@/lib/format'

function MembershipRow({ membership }: { membership: Membership }) {
  const venue = useVenue(membership.venue_id)
  return (
    <li className="flex items-center justify-between rounded-2xl border p-4">
      <div className="flex items-center gap-3">
        <div className="grid size-10 place-items-center rounded-xl bg-primary/10 text-primary"><BadgePercent className="size-5" /></div>
        <div>
          <p className="font-medium">{venue.data?.name ?? `Venue #${membership.venue_id}`}</p>
          <p className="text-xs text-muted-foreground">{membership.valid_from} to {membership.valid_to}</p>
        </div>
      </div>
      <Badge>{Number(membership.discount_percent)}% off</Badge>
    </li>
  )
}


const fail = (e: unknown, fallback: string) => toast.error(e instanceof ApiError ? e.message : fallback)

// photo: upload it, then save the returned address on the profile
function AvatarPicker({ user }: { user: User }) {
  const upload = useUploadAvatar()
  const update = useUpdateProfile()
  const input = useRef<HTMLInputElement>(null)
  const busy = upload.isPending || update.isPending

  function pick(file: File | undefined) {
    if (!file) return
    if (file.size > 2 * 1024 * 1024) return toast.error('The photo must be smaller than 2 MB')
    upload.mutate(file, {
      onSuccess: ({ url }) => update.mutate({ avatar_url: url }, { onSuccess: () => toast.success('Photo updated'), onError: (e) => fail(e, 'Could not save the photo') }),
      onError: (e) => fail(e, 'Upload failed'),
    })
  }

  return (
    <div className="relative">
      <Avatar className="size-20">
        {user.avatar_url && <AvatarImage src={user.avatar_url} alt="" />}
        <AvatarFallback className="bg-primary text-2xl font-bold text-primary-foreground">
          {user.name.split(' ').map((part) => part[0]).slice(0, 2).join('').toUpperCase()}
        </AvatarFallback>
      </Avatar>
      <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => { pick(e.target.files?.[0]); e.target.value = '' }} />
      <Button size="icon-sm" className="absolute -right-1 -bottom-1 rounded-full" aria-label="Change photo" disabled={busy} onClick={() => input.current?.click()}>
        {busy ? <Loader2 className="size-3.5 animate-spin" /> : <Camera className="size-3.5" />}
      </Button>
      {user.avatar_url && (
        <Button size="icon-sm" variant="ghost" className="absolute -bottom-1 -left-1 rounded-full" aria-label="Remove photo" disabled={busy}
          onClick={() => update.mutate({ avatar_url: '' }, { onSuccess: () => toast.success('Photo removed'), onError: (e) => fail(e, 'Could not remove the photo') })}>
          <Trash2 className="size-3.5" />
        </Button>
      )}
    </div>
  )
}

function EditInfo({ user }: { user: User }) {
  const update = useUpdateProfile()
  const [name, setName] = useState(user.name)
  const [phone, setPhone] = useState(user.phone)
  useEffect(() => { setName(user.name); setPhone(user.phone) }, [user.name, user.phone])
  const changed = name.trim() !== user.name || phone !== user.phone
  const valid = name.trim().length >= 2 && /^\+?[0-9]{7,15}$/.test(phone)

  return (
    <section className="rounded-3xl border bg-card p-6">
      <h2 className="mb-4 text-xl font-bold">My information</h2>
      <form
        className="grid gap-4 sm:grid-cols-2"
        onSubmit={(event) => {
          event.preventDefault()
          update.mutate({ name: name.trim(), phone }, { onSuccess: () => toast.success('Information saved'), onError: (e) => fail(e, 'Could not save') })
        }}
      >
        <div className="space-y-1.5"><Label>Full name</Label><Input value={name} onChange={(e) => setName(e.target.value)} /></div>
        <div className="space-y-1.5"><Label>Phone</Label><Input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} /></div>
        <div className="space-y-1.5 sm:col-span-2"><Label>Email</Label><Input value={user.email} disabled readOnly /><p className="text-xs text-muted-foreground">The email is your sign in and cannot be changed here.</p></div>
        <div className="sm:col-span-2">
          <Button type="submit" disabled={!changed || !valid || update.isPending}>{update.isPending && <Loader2 className="size-4 animate-spin" />} Save changes</Button>
        </div>
      </form>
    </section>
  )
}

function ChangePassword() {
  const change = useChangePassword()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [again, setAgain] = useState('')
  const mismatch = again !== '' && again !== next

  return (
    <section className="rounded-3xl border bg-card p-6">
      <h2 className="mb-4 flex items-center gap-2 text-xl font-bold"><KeyRound className="size-5" /> Change password</h2>
      <form
        className="grid gap-4 sm:grid-cols-3"
        onSubmit={(event) => {
          event.preventDefault()
          change.mutate({ current_password: current, new_password: next }, {
            onSuccess: () => { toast.success('Password changed'); setCurrent(''); setNext(''); setAgain('') },
            onError: (e) => fail(e, 'Could not change the password'),
          })
        }}
      >
        <div className="space-y-1.5"><Label>Current password</Label><PasswordInput autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} /></div>
        <div className="space-y-1.5"><Label>New password</Label><PasswordInput autoComplete="new-password" placeholder="At least 8 characters" value={next} onChange={(e) => setNext(e.target.value)} /></div>
        <div className="space-y-1.5"><Label>Repeat new password</Label><PasswordInput autoComplete="new-password" value={again} onChange={(e) => setAgain(e.target.value)} />{mismatch && <p className="text-xs text-destructive">Does not match</p>}</div>
        <div className="sm:col-span-3">
          <Button type="submit" disabled={!current || next.length < 8 || next !== again || change.isPending}>{change.isPending && <Loader2 className="size-4 animate-spin" />} Change password</Button>
        </div>
      </form>
    </section>
  )
}

export function ProfilePage() {
  const { data: user } = useMe()
  const memberships = useMyMemberships()
  const payments = usePaymentHistory({ size: 8 })

  if (!user) return <div className="mx-auto max-w-3xl px-4 py-10"><Skeleton className="h-48 rounded-3xl" /></div>

  return (
    <div className="mx-auto max-w-3xl space-y-8 px-4 py-10 sm:px-6">
      <div className="flex items-center gap-5 rounded-3xl border bg-card p-6 md:p-8">
        <AvatarPicker user={user} />
        <div>
          <h1 className="text-2xl font-bold">{user.name}</h1>
          <Badge variant="secondary" className="mt-1 capitalize">{user.role}</Badge>
          <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted-foreground">
            <span className="inline-flex items-center gap-1.5"><Mail className="size-4" />{user.email}</span>
            <span className="inline-flex items-center gap-1.5"><Phone className="size-4" />{user.phone}</span>
          </div>
        </div>
      </div>

      <EditInfo user={user} />
      <ChangePassword />

      <section>
        <h2 className="mb-3 text-xl font-bold">Memberships</h2>
        {memberships.data && memberships.data.items.length > 0 ? (
          <ul className="space-y-3">{memberships.data.items.map((item) => <MembershipRow key={item.id} membership={item} />)}</ul>
        ) : (
          <EmptyState title="No memberships" text="Venues can give you a discount as a member. Ask your venue." />
        )}
      </section>

      <section>
        <h2 className="mb-3 text-xl font-bold">Payment history</h2>
        {payments.data && payments.data.items.length > 0 ? (
          <ul className="divide-y rounded-2xl border bg-card">
            {payments.data.items.map((payment) => (
              <li key={payment.id} className="flex items-center justify-between gap-4 px-4 py-3.5">
                <div>
                  <Link to={`/bookings/${payment.booking_id}`} className="font-medium hover:text-primary">Booking #{payment.booking_id}</Link>
                  <p className="text-xs capitalize text-muted-foreground">{payment.payment_type} · {payment.gateway}</p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-semibold">{money(payment.amount)}</span>
                  <StatusBadge status={payment.status} />
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted-foreground">No payments yet.</p>
        )}
      </section>
    </div>
  )
}
