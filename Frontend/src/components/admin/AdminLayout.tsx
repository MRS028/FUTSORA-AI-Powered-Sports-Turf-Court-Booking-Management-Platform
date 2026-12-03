import { NavLink, Outlet } from 'react-router'
import {
  BarChart3, Building2, CalendarDays, ClipboardList, CreditCard, Mail, Receipt, Settings, Tag, Users,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useMe } from '@/api/hooks'
import type { UserRole } from '@/api/types'
import { cn } from '@/lib/utils'

interface Item { to: string; label: string; icon: LucideIcon; roles: UserRole[]; end?: boolean }

const ITEMS: Item[] = [
  { to: '/admin', label: 'Overview', icon: BarChart3, roles: ['admin'], end: true },
  { to: '/admin/bookings', label: 'Bookings', icon: CalendarDays, roles: ['admin', 'staff'] },
  { to: '/admin/daily', label: 'Daily report', icon: ClipboardList, roles: ['admin', 'staff'] },
  { to: '/admin/payments', label: 'Payments', icon: CreditCard, roles: ['admin'] },
  { to: '/admin/messages', label: 'Messages', icon: Mail, roles: ['admin'] },
  { to: '/admin/refunds', label: 'Refunds', icon: Receipt, roles: ['admin'] },
  { to: '/admin/venues', label: 'Venues & courts', icon: Building2, roles: ['admin'] },
  { to: '/admin/offers', label: 'Offers & prices', icon: Tag, roles: ['admin'] },
  { to: '/admin/users', label: 'Users', icon: Users, roles: ['admin'] },
  { to: '/admin/settings', label: 'Settings', icon: Settings, roles: ['admin'] },
]

export function AdminLayout() {
  const { data: user } = useMe()
  const items = ITEMS.filter((item) => user && item.roles.includes(user.role))

  return (
    <div className="mx-auto flex max-w-[90rem] flex-col gap-6 px-4 py-6 sm:px-6 lg:flex-row lg:py-8">
      <aside className="lg:sticky lg:top-24 lg:h-fit lg:w-60 lg:shrink-0">
        <p className="mb-3 hidden px-3 text-xs font-semibold tracking-wider text-muted-foreground uppercase lg:block">
          {user?.role === 'admin' ? 'Admin' : 'Staff'} panel
        </p>
        <nav className="flex gap-1 overflow-x-auto pb-1 lg:flex-col lg:overflow-visible lg:pb-0">
          {items.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                cn(
                  'flex shrink-0 items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-medium whitespace-nowrap transition-colors',
                  isActive ? 'bg-primary text-primary-foreground shadow-md shadow-primary/20' : 'text-muted-foreground hover:bg-muted hover:text-foreground',
                )
              }
            >
              <Icon className="size-4.5" /> {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="min-w-0 flex-1">
        <Outlet />
      </div>
    </div>
  )
}
