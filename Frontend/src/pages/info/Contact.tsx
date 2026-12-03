import { useState } from 'react'
import { Link } from 'react-router'
import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { toast } from 'sonner'
import { CheckCircle2, Loader2, MessageCircle, Store } from 'lucide-react'
import { Block, IconCard, InfoHero } from '@/components/info/parts'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { ApiError } from '@/api/client'
import { useMe, useSendContact } from '@/api/hooks'

const schema = z.object({
  name: z.string().trim().min(2, 'Enter your name').max(100),
  email: z.string().trim().email('Enter a valid email'),
  subject: z.string().trim().min(2, 'Add a subject').max(150),
  message: z.string().trim().min(10, 'Write at least 10 characters').max(2000),
})

function ContactForm() {
  const [sent, setSent] = useState(false)
  const { data: user } = useMe()
  const send = useSendContact()
  const { register, handleSubmit, reset, formState: { errors } } = useForm({
    resolver: zodResolver(schema),
    values: { name: user?.name ?? '', email: user?.email ?? '', subject: '', message: '' },
  })

  const onSubmit = handleSubmit((values) =>
    send.mutate(values, {
      onSuccess: () => { setSent(true); reset() },
      onError: (error) => toast.error(error instanceof ApiError ? error.message : 'Could not send your message'),
    }),
  )

  if (sent) {
    return (
      <div className="rounded-2xl border bg-card p-8 text-center">
        <CheckCircle2 className="mx-auto size-12 text-success" strokeWidth={1.5} />
        <h3 className="mt-4 text-lg font-semibold">Message sent</h3>
        <p className="mt-1 text-sm text-muted-foreground">Thank you. The team reads every message and will answer by email.</p>
        <Button variant="outline" className="mt-5" onClick={() => setSent(false)}>Send another</Button>
      </div>
    )
  }

  return (
    <form onSubmit={onSubmit} className="space-y-4 rounded-2xl border bg-card p-6" noValidate>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-1.5">
          <Label htmlFor="c-name">Name</Label>
          <Input id="c-name" autoComplete="name" {...register('name')} />
          {errors.name && <p className="text-xs text-destructive">{errors.name.message}</p>}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="c-email">Email</Label>
          <Input id="c-email" type="email" autoComplete="email" {...register('email')} />
          {errors.email && <p className="text-xs text-destructive">{errors.email.message}</p>}
        </div>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="c-subject">Subject</Label>
        <Input id="c-subject" {...register('subject')} />
        {errors.subject && <p className="text-xs text-destructive">{errors.subject.message}</p>}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="c-message">Message</Label>
        <Textarea id="c-message" rows={5} {...register('message')} />
        {errors.message && <p className="text-xs text-destructive">{errors.message.message}</p>}
      </div>
      <Button type="submit" disabled={send.isPending}>
        {send.isPending && <Loader2 className="size-4 animate-spin" />} Send message
      </Button>
      <p className="text-xs text-muted-foreground">Used only to answer you. For a problem with a booking, contact the venue first.</p>
    </form>
  )
}

export function ContactPage() {
  return (
    <>
      <InfoHero eyebrow="Contact" title="How to get help" text="The fastest answer depends on what you need." />
      <Block>
        <div className="grid gap-8 lg:grid-cols-[1fr_1.2fr]">
          <div className="grid content-start gap-4">
            <IconCard icon={MessageCircle} title="Ask the assistant" text="Open the chat button at the bottom right. It answers in Bangla or English, any time, about courts, prices and rules." />
            <IconCard icon={Store} title="Problem with a booking" text="Contact the venue directly. Its phone number and address are on the venue page. Keep your booking number ready." />
          </div>
          <div>
            <h2 className="mb-3 text-lg font-semibold">Send us a message</h2>
            <ContactForm />
          </div>
        </div>
        <p className="mt-8 text-sm text-muted-foreground">
          Looking for answers first? Read the <Link to="/faq" className="font-medium text-primary hover:underline">FAQ</Link> or{' '}
          <Link to="/how-it-works" className="font-medium text-primary hover:underline">how it works</Link>.
        </p>
      </Block>
    </>
  )
}
