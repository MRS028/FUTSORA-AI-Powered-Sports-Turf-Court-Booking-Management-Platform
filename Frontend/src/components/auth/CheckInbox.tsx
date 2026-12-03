import { Link } from 'react-router'
import { toast } from 'sonner'
import { Loader2, MailCheck } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { AuthShell } from '@/components/auth/AuthShell'
import { ApiError } from '@/api/client'
import { useResendVerification } from '@/api/hooks'

// shown after sign up, and when someone tries to sign in before confirming the email
export function CheckInbox({ email, title, onBack }: { email: string; title: string; onBack?: () => void }) {
  const resend = useResendVerification()

  return (
    <AuthShell
      title={title}
      text={`We sent a confirmation link to ${email}. Open it to activate your account.`}
      footer={onBack ? <button className="font-medium text-primary hover:underline" onClick={onBack}>Back to sign in</button> : <>Already confirmed? <Link to="/login" className="font-medium text-primary hover:underline">Sign in</Link></>}
    >
      <div className="space-y-4 text-center">
        <div className="mx-auto grid size-16 place-items-center rounded-full bg-primary/15 text-primary"><MailCheck className="size-8" /></div>
        <p className="text-sm text-muted-foreground">The link works for 24 hours. Check the spam folder if you cannot find it.</p>
        <Button
          variant="outline"
          className="w-full"
          disabled={resend.isPending}
          onClick={() => resend.mutate(email, {
            onSuccess: () => toast.success('If the account needs it, a new link is on its way'),
            onError: (e) => toast.error(e instanceof ApiError ? e.message : 'Could not send the email'),
          })}
        >
          {resend.isPending && <Loader2 className="size-4 animate-spin" />} Send the email again
        </Button>
      </div>
    </AuthShell>
  )
}
