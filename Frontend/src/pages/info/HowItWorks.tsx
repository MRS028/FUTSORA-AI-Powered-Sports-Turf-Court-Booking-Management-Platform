import { CheckCircle2, CreditCard, Search, Smile, Undo2 } from 'lucide-react'
import { Block, Cta, InfoHero } from '@/components/info/parts'

const steps = [
  { icon: Search, title: 'Find a court', text: 'Browse venues by area or courts by sport and price. Every venue page shows its opening hours, facilities, terms and booking policy.' },
  { icon: CheckCircle2, title: 'Choose your slots', text: 'Pick a day and one or more slots in a row. Slots are 90 minutes. The price is shown before you book, including any offer or price change for that day.' },
  { icon: CreditCard, title: 'Pay the advance', text: 'Press "Book and pay advance". Your slot is held while you pay on the SSLCommerz page. If you do not pay in time, the slot is released.' },
  { icon: Smile, title: 'Get your confirmation', text: 'After the gateway confirms the payment, your booking is confirmed and we send an email. Pay the rest at the venue or online, then play.' },
  { icon: Undo2, title: 'Cancel if plans change', text: 'Cancel from My bookings. If you cancel early enough, the venue can refund part of what you paid, by the policy shown on the venue page.' },
]

export function HowItWorksPage() {
  return (
    <>
      <InfoHero eyebrow="How it works" title="From search to kick-off in five steps" text="No account is needed to look around. You sign in only when you book." />
      <Block>
        <ol className="relative space-y-6 border-l pl-8 sm:pl-10">
          {steps.map(({ icon: Icon, title, text }, index) => (
            <li key={title} className="relative">
              <span className="absolute -left-[2.9rem] grid size-9 place-items-center rounded-full bg-primary text-sm font-bold text-primary-foreground sm:-left-[3.4rem]">{index + 1}</span>
              <div className="rounded-2xl border bg-card p-5">
                <h3 className="flex items-center gap-2 text-lg font-semibold"><Icon className="size-5 text-primary" /> {title}</h3>
                <p className="mt-1.5 text-muted-foreground">{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </Block>
      <Block title="Good to know">
        <ul className="grid gap-4 md:grid-cols-2">
          {[
            'Your account must be confirmed with the link we email you before you can sign in.',
            'A payment is never counted just because your browser returned to our site. Our server checks it with the gateway.',
            'You can hold only a few unpaid bookings at a time, so one person cannot block many slots.',
            'The assistant can prepare a booking for you, but nothing is booked until you press Confirm.',
          ].map((text) => (
            <li key={text} className="flex gap-3 rounded-2xl border bg-card p-4 text-sm text-muted-foreground">
              <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-primary" /> {text}
            </li>
          ))}
        </ul>
      </Block>
      <Cta title="Try it now" text="Pick a court and see the live slots." to="/courts" label="Browse courts" />
    </>
  )
}
