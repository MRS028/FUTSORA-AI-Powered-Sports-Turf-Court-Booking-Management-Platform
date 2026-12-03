import { BadgePercent, CalendarDays, Clock, Tag, TrendingUp, Wallet } from 'lucide-react'
import { Block, Cta, IconCard, InfoHero } from '@/components/info/parts'

const parts = [
  { icon: Clock, title: 'Price per slot', text: 'Each court has a base price per 90 minute slot. Venues can set different prices for weekday and weekend hours, for example a higher peak price in the evening.' },
  { icon: TrendingUp, title: 'Price changes', text: 'On special days, such as Eid or tournaments, the venue can raise the price by a percentage for chosen dates.' },
  { icon: Tag, title: 'Offers', text: 'Venues can give a discount on chosen dates or courts. The slot list and your quote show the changed price, with the offer name.' },
  { icon: BadgePercent, title: 'Membership discount', text: 'Members of a venue get a percentage off. It is taken last, after any offer or price change.' },
  { icon: Wallet, title: 'Advance payment', text: 'You pay a percentage of the total when you book. The venue chooses the percentage, and you see the exact amount before paying.' },
  { icon: CalendarDays, title: 'Cancellation and refund', text: 'Each venue sets how many hours before the game you can cancel and what percent is refunded. These are shown on the venue page.' },
]

export function PricingPage() {
  return (
    <>
      <InfoHero eyebrow="Prices and policies" title="Clear prices before you pay" text="There are no hidden fees. The server calculates your final price, and you see it before you confirm." />
      <Block title="How your price is made">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {parts.map((item) => <IconCard key={item.title} {...item} />)}
        </div>
      </Block>
      <Block title="An example">
        <div className="max-w-xl rounded-2xl border bg-card p-6 text-sm">
          <p className="mb-4 text-muted-foreground">Demo numbers only: a futsal court, one evening slot, with a 10% offer and a 10% member discount.</p>
          <dl className="space-y-2.5">
            <div className="flex justify-between"><dt className="text-muted-foreground">Evening slot price</dt><dd>৳2,000</dd></div>
            <div className="flex justify-between"><dt className="text-muted-foreground">Offer (-10%)</dt><dd>৳1,800</dd></div>
            <div className="flex justify-between"><dt className="text-muted-foreground">Member discount (-10%)</dt><dd>- ৳180</dd></div>
            <div className="flex justify-between border-t pt-2.5 text-base font-semibold"><dt>Total</dt><dd>৳1,620</dd></div>
            <div className="flex justify-between rounded-xl bg-primary/10 px-3 py-2.5 font-medium text-primary"><dt>Advance (30%)</dt><dd>৳486</dd></div>
          </dl>
        </div>
      </Block>
      <Cta title="See live prices" text="Open any court to see the price of every slot." to="/courts" label="Browse courts" />
    </>
  )
}
