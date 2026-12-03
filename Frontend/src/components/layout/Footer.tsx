import { Link } from 'react-router'
import { Logo } from '@/components/brand/Logo'
import { useAuth } from '@/stores/auth'

export function Footer() {
  const token = useAuth((state) => state.token)
  return (
    <footer className="mt-24 border-t">
      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-12 sm:grid-cols-2 sm:px-6 lg:grid-cols-6">
        <div className="sm:col-span-2">
          <Logo />
          <p className="mt-4 max-w-sm text-sm text-muted-foreground">
            Book futsal, cricket and badminton courts in minutes. Live availability, fair prices and
            secure online payment.
          </p>
        </div>
        <div>
          <h4 className="mb-3 text-sm font-semibold">Explore</h4>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li><Link className="hover:text-foreground" to="/venues">Venues</Link></li>
            <li><Link className="hover:text-foreground" to="/courts">Courts</Link></li>
            <li><Link className="hover:text-foreground" to="/bookings">My bookings</Link></li>
          </ul>
        </div>
        <div>
          <h4 className="mb-3 text-sm font-semibold">Learn</h4>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li><Link className="hover:text-foreground" to="/how-it-works">How it works</Link></li>
            <li><Link className="hover:text-foreground" to="/sports">Sports guide</Link></li>
            <li><Link className="hover:text-foreground" to="/pricing">Prices and policies</Link></li>
            <li><Link className="hover:text-foreground" to="/areas">Areas</Link></li>
            <li><Link className="hover:text-foreground" to="/faq">FAQ</Link></li>
          </ul>
        </div>
        <div>
          <h4 className="mb-3 text-sm font-semibold">Company</h4>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li><Link className="hover:text-foreground" to="/about">About</Link></li>
            <li><Link className="hover:text-foreground" to="/contact">Contact</Link></li>
            <li><Link className="hover:text-foreground" to="/terms">Terms of use</Link></li>
            <li><Link className="hover:text-foreground" to="/privacy">Privacy</Link></li>
          </ul>
        </div>
        <div>
          <h4 className="mb-3 text-sm font-semibold">Account</h4>
          <ul className="space-y-2 text-sm text-muted-foreground">
            {token ? (
              <li><Link className="hover:text-foreground" to="/profile">Profile</Link></li>
            ) : (
              <>
                <li><Link className="hover:text-foreground" to="/login">Sign in</Link></li>
                <li><Link className="hover:text-foreground" to="/register">Create account</Link></li>
              </>
            )}
          </ul>
        </div>
      </div>
      <div className="border-t px-4 py-5 text-center text-xs text-muted-foreground">
        FUTSORA is a university project. Venue data and policies shown are demo data.
      </div>
    </footer>
  )
}
