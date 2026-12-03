import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '@/stores/auth'
import { useMe } from '@/api/hooks'
import type { UserRole } from '@/api/types'
import { Skeleton } from '@/components/ui/skeleton'

// Shows the page only for a logged in user (and, if roles are given, only for these roles).
// The role comes from the server (/auth/me), not from the browser.
export function RequireAuth({ roles }: { roles?: UserRole[] }) {
  const token = useAuth((state) => state.token)
  const location = useLocation()
  const { data: user, isLoading } = useMe()

  if (!token) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  if (isLoading || !user) {
    return (
      <div className="mx-auto max-w-7xl space-y-4 px-4 py-10">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }
  if (roles && !roles.includes(user.role)) {
    return (
      <div className="mx-auto max-w-md px-4 py-24 text-center">
        <h1 className="text-2xl font-bold">No access</h1>
        <p className="mt-2 text-muted-foreground">Your account cannot open this page.</p>
      </div>
    )
  }
  return <Outlet />
}
