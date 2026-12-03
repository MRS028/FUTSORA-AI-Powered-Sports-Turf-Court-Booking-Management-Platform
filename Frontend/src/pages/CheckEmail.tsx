import { Navigate, useLocation } from 'react-router'
import { CheckInbox } from '@/components/auth/CheckInbox'

// where a new user lands right after sign up. The email comes from the sign up page.
export function CheckEmailPage() {
  const email = (useLocation().state as { email?: string } | null)?.email
  // opened directly (no email known): nothing to show here
  if (!email) return <Navigate to="/register" replace />
  return <CheckInbox email={email} title="Check your inbox" />
}
