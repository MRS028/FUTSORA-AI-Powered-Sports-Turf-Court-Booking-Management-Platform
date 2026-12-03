import { Link } from 'react-router'
import { BadgePercent, Mail, Phone } from 'lucide-react'
import { Skeleton } from '@/components/ui/skeleton'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { StatusBadge } from '@/components/common/StatusBadge'
import { EmptyState } from '@/components/common/states'
import { useMe, useMyMemberships, usePaymentHistory, useVenue } from '@/api/hooks'
import type { Membership } from '@/api/types'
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

export function ProfilePage() {
  const { data: user } = useMe()
  const memberships = useMyMemberships()
  const payments = usePaymentHistory({ size: 8 })

  if (!user) return <div className="mx-auto max-w-3xl px-4 py-10"><Skeleton className="h-48 rounded-3xl" /></div>

  return (
    <div className="mx-auto max-w-3xl space-y-8 px-4 py-10 sm:px-6">
      <div className="flex items-center gap-5 rounded-3xl border bg-card p-6 md:p-8">
        <Avatar className="size-20">
          <AvatarFallback className="bg-primary text-2xl font-bold text-primary-foreground">
            {user.name.split(' ').map((part) => part[0]).slice(0, 2).join('').toUpperCase()}
          </AvatarFallback>
        </Avatar>
        <div>
          <h1 className="text-2xl font-bold">{user.name}</h1>
          <Badge variant="secondary" className="mt-1 capitalize">{user.role}</Badge>
          <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted-foreground">
            <span className="inline-flex items-center gap-1.5"><Mail className="size-4" />{user.email}</span>
            <span className="inline-flex items-center gap-1.5"><Phone className="size-4" />{user.phone}</span>
          </div>
        </div>
      </div>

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
