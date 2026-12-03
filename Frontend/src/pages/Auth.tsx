import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link, useLocation, useNavigate } from 'react-router'
import { toast } from 'sonner'
import { z } from 'zod'
import { Loader2 } from 'lucide-react'
import { useLogin, useRegister } from '@/api/hooks'
import { ApiError } from '@/api/client'
import { LogoMark } from '@/components/brand/Logo'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

function AuthShell({ title, text, children, footer }: { title: string; text: string; children: React.ReactNode; footer: React.ReactNode }) {
  return (
    <div className="relative grid min-h-[calc(100svh-4rem)] place-items-center overflow-hidden px-4 py-12">
      <div className="bg-grid absolute inset-0" />
      <div className="absolute top-1/4 left-1/2 size-96 -translate-x-1/2 rounded-full bg-primary/15 blur-3xl" />
      <div className="glass relative w-full max-w-md rounded-3xl p-8 shadow-2xl">
        <LogoMark className="mb-5 size-11" />
        <h1 className="text-2xl font-bold">{title}</h1>
        <p className="mt-1 text-sm text-muted-foreground">{text}</p>
        <div className="mt-6">{children}</div>
        <p className="mt-6 text-center text-sm text-muted-foreground">{footer}</p>
      </div>
    </div>
  )
}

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
  const { register, handleSubmit, formState: { errors } } = useForm({ resolver: zodResolver(loginSchema) })

  const onSubmit = handleSubmit((values) =>
    login.mutate(values, {
      onSuccess: () => {
        toast.success('Welcome back')
        navigate(from, { replace: true })
      },
      onError: (error) => toast.error(error instanceof ApiError ? error.message : 'Login failed'),
    }),
  )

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
          <Input type="password" autoComplete="current-password" placeholder="••••••••" {...register('password')} />
        </Field>
        <Button type="submit" className="w-full" size="lg" disabled={login.isPending}>
          {login.isPending && <Loader2 className="size-4 animate-spin" />} Sign in
        </Button>
      </form>
    </AuthShell>
  )
}

const registerSchema = z.object({
  name: z.string().min(2, 'Enter your name'),
  email: z.string().email('Enter a valid email'),
  phone: z.string().min(11, 'Enter a valid phone number'),
  password: z.string().min(8, 'At least 8 characters'),
})

export function RegisterPage() {
  const navigate = useNavigate()
  const signUp = useRegister()
  const login = useLogin()
  const { register, handleSubmit, formState: { errors } } = useForm({ resolver: zodResolver(registerSchema) })

  const onSubmit = handleSubmit((values) =>
    signUp.mutate(values, {
      onSuccess: () =>
        // sign the new user in right away
        login.mutate(
          { email: values.email, password: values.password },
          { onSuccess: () => { toast.success('Account created'); navigate('/') } },
        ),
      onError: (error) => toast.error(error instanceof ApiError ? error.message : 'Could not create the account'),
    }),
  )

  const busy = signUp.isPending || login.isPending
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
          <Input type="password" autoComplete="new-password" placeholder="At least 8 characters" {...register('password')} />
        </Field>
        <Button type="submit" className="w-full" size="lg" disabled={busy}>
          {busy && <Loader2 className="size-4 animate-spin" />} Create account
        </Button>
      </form>
    </AuthShell>
  )
}
