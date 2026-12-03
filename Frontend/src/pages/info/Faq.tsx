import { ChevronDown } from 'lucide-react'
import { Block, Cta, InfoHero } from '@/components/info/parts'

const groups: { title: string; items: [string, string][] }[] = [
  {
    title: 'Booking',
    items: [
      ['Do I need an account to look at courts?', 'No. You can browse venues, courts, free slots and prices without signing in. You sign in only to book.'],
      ['How long is a slot?', 'Every slot is 90 minutes. You can pick several slots in a row.'],
      ['Are venues open all day?', 'Venues are open 24 hours by default, but a venue can set its own opening hours. The venue page shows them.'],
      ['What if two people try to book the same slot?', 'Only one booking can exist for a court at a time. The second person is told the slot is taken.'],
      ['Why was my unpaid booking cancelled?', 'An unpaid booking is held for a short time set by the venue. If the advance is not paid in time, the slot is released for others.'],
    ],
  },
  {
    title: 'Payment and refunds',
    items: [
      ['How do I pay?', 'You pay the advance online through SSLCommerz (cards and mobile banking). We never see or store your card details.'],
      ['When is my booking confirmed?', 'After SSLCommerz confirms the payment to our server. Returning to the site alone does not confirm it.'],
      ['Can I get a refund?', 'If you cancel early enough, the venue refunds a percentage by its policy. The cancellation window and percentage are on each venue page. A refund is final only after the gateway confirms it.'],
      ['I paid but my booking is still pending.', 'Wait a minute and open My bookings again. If it stays pending, contact the venue with your booking number.'],
    ],
  },
  {
    title: 'Account',
    items: [
      ['I did not get the confirmation email.', 'Check your spam folder. On the sign in page you can ask for a new link. Links work for 24 hours.'],
      ['Can I change my name, phone or photo?', 'Yes, from Profile. You can also change your password there.'],
      ['Is my data safe?', 'Passwords are stored as one-way hashes. We keep only what is needed for bookings. See the Privacy page.'],
    ],
  },
  {
    title: 'Assistant',
    items: [
      ['What can the assistant do?', 'It answers in Bangla or English about venues, courts, free slots, prices and venue rules. It can prepare a booking for you.'],
      ['Will it book without asking me?', 'No. It shows a booking card and you must press Confirm. It cannot take payments or cancel bookings.'],
      ['Is it always right?', 'Not always. It can make mistakes, so the booking page is the final source for slots and prices.'],
    ],
  },
]

export function FaqPage() {
  return (
    <>
      <InfoHero eyebrow="FAQ" title="Questions we hear most" text="Short answers about booking, payment, refunds and your account." />
      <Block>
        <div className="mx-auto max-w-3xl space-y-10">
          {groups.map((group) => (
            <section key={group.title}>
              <h2 className="mb-4 text-xl font-bold">{group.title}</h2>
              <div className="space-y-3">
                {group.items.map(([question, answer]) => (
                  <details key={question} className="group rounded-2xl border bg-card px-5 py-4 open:border-primary/40">
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-medium">
                      {question}
                      <ChevronDown className="size-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-180" />
                    </summary>
                    <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{answer}</p>
                  </details>
                ))}
              </div>
            </section>
          ))}
        </div>
      </Block>
      <Cta title="Still have a question?" text="Ask the assistant (bottom right) or see how to reach us." to="/contact" label="Contact" />
    </>
  )
}
