import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router'
import { LayoutDashboard, LogOut, Menu, Receipt, Ticket, UserRound } from 'lucide-react'
import { Logo } from '@/components/brand/Logo'
import { ThemeToggle } from './ThemeToggle'
import { NotificationBell } from '@/components/notifications/NotificationBell'
import { Button } from '@/components/ui/button'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuGroup,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Sheet, SheetContent, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { useMe } from '@/api/hooks'
import { useAuth } from '@/stores/auth'
import { cn } from '@/lib/utils'

const links = [
  { to: '/venues', label: 'Venues' },
  { to: '/courts', label: 'Courts' },
]
// shown on wide screens and in the phone menu
const infoLinks = [
  { to: '/sports', label: 'Sports' },
  { to: '/how-it-works', label: 'How it works' },
  { to: '/pricing', label: 'Pricing' },
  { to: '/faq', label: 'FAQ' },
]

function initials(name: string) {
  return name
    .split(' ')
    .map((part) => part[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()
}

export function Navbar() {
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const token = useAuth((state) => state.token)
  const logout = useAuth((state) => state.logout)
  const { data: user } = useMe()
  const isStaff = user?.role === 'admin' || user?.role === 'staff'

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    cn(
      'rounded-lg px-3 py-2 text-sm font-medium transition-colors hover:text-foreground',
      isActive ? 'text-foreground' : 'text-muted-foreground',
    )

  const signOut = () => {
    logout()
    navigate('/')
  }

  return (
    <header className="glass sticky top-0 z-40 border-x-0 border-t-0">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-8">
          <Logo />
          <nav className="hidden items-center gap-1 md:flex">
            {links.map((item) => (
              <NavLink key={item.to} to={item.to} className={linkClass}>
                {item.label}
              </NavLink>
            ))}
            {token && (
              <NavLink to="/bookings" className={linkClass}>
                My bookings
              </NavLink>
            )}
            {infoLinks.map((item) => (
              <NavLink key={item.to} to={item.to} className={(state) => cn(linkClass(state), 'hidden xl:inline-flex')}>
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="flex items-center gap-1.5">
          <ThemeToggle />
          {token && user && <NotificationBell />}
          {token && user ? (
            <DropdownMenu>
              <DropdownMenuTrigger
                render={
                  <Button variant="ghost" className="gap-2 px-2">
                    <Avatar className="size-8">
                      {user.avatar_url && <AvatarImage src={user.avatar_url} alt="" />}
                      <AvatarFallback className="bg-primary text-xs font-semibold text-primary-foreground">
                        {initials(user.name)}
                      </AvatarFallback>
                    </Avatar>
                    <span className="hidden text-sm font-medium sm:inline">{user.name.split(' ')[0]}</span>
                  </Button>
                }
              />
              <DropdownMenuContent align="end" className="w-56">
                {/* Base UI wants a label inside a group */}
                <DropdownMenuGroup>
                  <DropdownMenuLabel>
                    <div className="text-sm font-semibold">{user.name}</div>
                    <div className="text-xs font-normal capitalize text-muted-foreground">{user.role}</div>
                  </DropdownMenuLabel>
                </DropdownMenuGroup>
                <DropdownMenuSeparator />
                <DropdownMenuItem render={<Link to="/bookings" />}>
                  <Ticket className="size-4" /> My bookings
                </DropdownMenuItem>
                <DropdownMenuItem render={<Link to="/refunds" />}>
                  <Receipt className="size-4" /> My refunds
                </DropdownMenuItem>
                <DropdownMenuItem render={<Link to="/profile" />}>
                  <UserRound className="size-4" /> Profile
                </DropdownMenuItem>
                {isStaff && (
                  <DropdownMenuItem render={<Link to="/admin" />}>
                    <LayoutDashboard className="size-4" /> Dashboard
                  </DropdownMenuItem>
                )}
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={signOut}>
                  <LogOut className="size-4" /> Sign out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          ) : (
            <div className="hidden items-center gap-2 sm:flex">
              <Button variant="ghost" render={<Link to="/login" />}>
                Sign in
              </Button>
              <Button render={<Link to="/register" />}>Get started</Button>
            </div>
          )}
          <Button variant="ghost" size="icon" className="md:hidden" onClick={() => setOpen(true)} aria-label="Menu">
            <Menu className="size-5" />
          </Button>
        </div>
      </div>

      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent side="right" className="w-72">
          <SheetHeader>
            <SheetTitle>Menu</SheetTitle>
          </SheetHeader>
          <div className="flex flex-col gap-1 px-4">
            {[...links, ...(token ? [{ to: '/bookings', label: 'My bookings' }, { to: '/refunds', label: 'My refunds' }] : []), ...infoLinks, { to: '/about', label: 'About' }, { to: '/contact', label: 'Contact' }].map((item) => (
              <NavLink key={item.to} to={item.to} className={linkClass} onClick={() => setOpen(false)}>
                {item.label}
              </NavLink>
            ))}
            {!token && (
              <div className="mt-4 flex flex-col gap-2">
                <Button variant="outline" render={<Link to="/login" onClick={() => setOpen(false)} />}>
                  Sign in
                </Button>
                <Button render={<Link to="/register" onClick={() => setOpen(false)} />}>Get started</Button>
              </div>
            )}
          </div>
        </SheetContent>
      </Sheet>
    </header>
  )
}
