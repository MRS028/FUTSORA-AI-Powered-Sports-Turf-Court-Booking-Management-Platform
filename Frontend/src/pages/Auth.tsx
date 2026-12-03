import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useLocation, useNavigate } from 'react-router'
import { toast } from 'sonner'
import { z } from 'zod'
import { Loader2 } from 'lucide-react'
import { useLogin, useRegister } from '@/api/hooks'
import { ApiError } from '@/api/client'
import { AuthShell } from '@/components/auth/AuthShell'
import { CheckInbox } from '@/components/auth/CheckInbox'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { PasswordInput } from '@/components/ui/password-input'
import { Label } from '@/components/ui/label'

function Field({ label, error, children }: { label: string; error?: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1.5">
      <Label>{label}</Label>
      {children}
      {error && <p className="text-xs text-destructive">{error}</p>}
    </div>
  )
}

const loginSchema = z.object({
  email: z.string().email('Enter a valid email'),
  password: z.string().min(1, 'Enter your password'),
})

export function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const login = useLogin()
  const from = (location.state as { from?: string } | null)?.from ?? '/'
  const [unverified, setUnverified] = useState<string | null>(null)
  const { register, handleSubmit, formState: { errors } } = useForm({ resolver: zodResolver(loginSchema) })

  const onSubmit = handleSubmit((values) =>
    login.mutate(values, {
      onSuccess: () => {
        toast.success('Welcome back')
        navigate(from, { replace: true })
      },
      onError: (error) => {
        // the password was right but the email link was not clicked yet
        if (error instanceof ApiError && error.code === 'EMAIL_NOT_VERIFIED') setUnverified(values.email)
        else toast.error(error instanceof ApiError ? error.message : 'Login failed')
      },
    }),
  )

  if (unverified) return <CheckInbox email={unverified} title="Confirm your email first" onBack={() => setUnverified(null)} />

  return (
    <AuthShell
      title="Welcome back"
      text="Sign in to book courts and manage your bookings."
      footer={<>New here? <Link to="/register" className="font-medium text-primary hover:underline">Create an account</Link></>}
    >
      <form onSubmit={onSubmit} className="space-y-4">
        <Field label="Email" error={errors.email?.message}>
          <Input type="email" autoComplete="email" placeholder="you@example.com" {...register('email')} />
        </Field>
        <Field label="Password" error={errors.password?.message}>
          <PasswordInput autoComplete="current-password" placeholder="••••••••" {...register('password')} />
        </Field>
        <Button type="submit" className="w-full" size="lg" disabled={login.isPending}>
          {login.isPending && <Loader2 className="size-4 animate-spin" />} Sign in
        </Button>
      </form>
    </AuthShell>
  )
}

const registerSchema = z
  .object({
    name: z.string().min(2, 'Enter your name'),
    email: z.string().email('Enter a valid email'),
    phone: z.string().min(11, 'Enter a valid phone number'),
    password: z.string().min(8, 'At least 8 characters'),
    confirm: z.string().min(1, 'Type the password again'),
  })
  .refine((values) => values.password === values.confirm, { path: ['confirm'], message: 'Passwords do not match' })

export function RegisterPage() {
  const signUp = useRegister()
  const [sentTo, setSentTo] = useState<string | null>(null)
  const { register, handleSubmit, formState: { errors } } = useForm({ resolver: zodResolver(registerSchema) })

  const onSubmit = handleSubmit(({ confirm: _confirm, ...values }) =>
    signUp.mutate(values, {
      // no auto login: the account is active only after the link in the email is clicked
      onSuccess: () => setSentTo(values.email),
      onError: (error) => toast.error(error instanceof ApiError ? error.message : 'Could not create the account'),
    }),
  )

  const busy = signUp.isPending
  if (sentTo) return <CheckInbox email={sentTo} title="Check your inbox" />
  return (
    <AuthShell
      title="Create your account"
      text="Join FUTSORA and book your next game in minutes."
      footer={<>Already have an account? <Link to="/login" className="font-medium text-primary hover:underline">Sign in</Link></>}
    >
      <form onSubmit={onSubmit} className="space-y-4">
        <Field label="Full name" error={errors.name?.message}>
          <Input autoComplete="name" placeholder="Your name" {...register('name')} />
        </Field>
        <Field label="Email" error={errors.email?.message}>
          <Input type="email" autoComplete="email" placeholder="you@example.com" {...register('email')} />
        </Field>
        <Field label="Phone" error={errors.phone?.message}>
          <Input type="tel" autoComplete="tel" placeholder="01XXXXXXXXX" {...register('phone')} />
        </Field>
        <Field label="Password" error={errors.password?.message}>
          <PasswordInput autoComplete="new-password" placeholder="At least 8 characters" {...register('password')} />
        </Field>
        <Field label="Confirm password" error={errors.confirm?.message}>
          <PasswordInput autoComplete="new-password" placeholder="Type it again" {...register('confirm')} />
        </Field>
        <Button type="submit" className="w-full" size="lg" disabled={busy}>
          {busy && <Loader2 className="size-4 animate-spin" />} Create account
        </Button>
      </form>
    </AuthShell>
  )
}
