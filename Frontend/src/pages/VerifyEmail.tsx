import { useEffect } from 'react'
import { Link, useSearchParams } from 'react-router'
import { CheckCircle2, Loader2, XCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { AuthShell } from '@/components/auth/AuthShell'
import { useVerifyEmail } from '@/api/hooks'
import { ApiError } from '@/api/client'

// the page behind the link in the confirmation email
export function VerifyEmailPage() {
  const [params] = useSearchParams()
  const token = params.get('token')
  const verify = useVerifyEmail()
  const { mutate } = verify

  useEffect(() => {
    // asking twice is harmless, the server accepts a link that was already used
    if (token) mutate(token)
  }, [token, mutate])

  const failed = !token || verify.isError
  const message = !token
    ? 'This link is not complete.'
    : verify.error instanceof ApiError ? verify.error.message : 'Something went wrong.'

  return (
    <AuthShell
      title={verify.isSuccess ? 'Email confirmed' : failed ? 'Link problem' : 'Confirming your email'}
      text={verify.isSuccess ? 'Your account is active now.' : failed ? message : 'One moment...'}
      footer={<>Need a new link? Try to <Link to="/login" className="font-medium text-primary hover:underline">sign in</Link> and we will offer to send one.</>}
    >
      <div className="space-y-4 text-center">
        {verify.isSuccess ? <CheckCircle2 className="mx-auto size-14 text-primary" /> : failed ? <XCircle className="mx-auto size-14 text-destructive" /> : <Loader2 className="mx-auto size-10 animate-spin text-primary" />}
        {verify.isSuccess && <Button className="w-full" size="lg" render={<Link to="/login" />}>Sign in</Button>}
      </div>
    </AuthShell>
  )
}
