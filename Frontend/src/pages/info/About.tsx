import { CalendarCheck, Clock, CreditCard, ShieldCheck, Sparkles, Users } from 'lucide-react'
import { Block, Cta, IconCard, InfoHero } from '@/components/info/parts'

const values = [
  { icon: CalendarCheck, title: 'Real availability', text: 'Every slot you see is checked against the database, so what is free on screen is free in real life.' },
  { icon: ShieldCheck, title: 'No double bookings', text: 'The database itself refuses two bookings for the same court and time, even when two people tap together.' },
  { icon: CreditCard, title: 'Safe payment', text: 'Payments go through SSLCommerz. We never see or store your card number. A payment counts only after the gateway confirms it to our server.' },
  { icon: Clock, title: 'Open when you are', text: 'Venues can be open 24 hours, in fixed 90 minute slots, so late games and early mornings are possible.' },
  { icon: Sparkles, title: 'Helpful assistant', text: 'Ask in Bangla or English about courts, prices and rules. The assistant never books for you: you always press Confirm.' },
  { icon: Users, title: 'Fair for venues', text: 'Venue owners set their own prices, offers, advance and refund rules. Players see them before they pay.' },
]

export function AboutPage() {
  return (
    <>
      <InfoHero eyebrow="About us" title="Sports booking that just works" text="FUTSORA helps players in Bangladesh find a futsal, cricket or badminton court and book it in minutes, without phone calls or waiting." />
      <Block title="The problem">
        <div className="grid gap-6 md:grid-cols-2">
          <p className="text-muted-foreground">
            Booking a turf often means calling several venues, waiting for a reply and hoping nobody else got the slot.
            Prices change from person to person, advance money is sent by mobile banking with no record, and double
            bookings start arguments.
          </p>
          <p className="text-muted-foreground">
            FUTSORA puts venues, live slots, prices, payment and refunds in one place. Players see the exact price
            first. Venue owners get a clear list of bookings, payments and reports.
          </p>
        </div>
      </Block>
      <Block title="What we care about">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {values.map((item) => <IconCard key={item.title} {...item} />)}
        </div>
      </Block>
      <Block title="About this project">
        <p className="max-w-3xl text-muted-foreground">
          FUTSORA is the final project of a Phitron AI/ML course. The venues, prices and policies you see are demo
          data written for the project, not real businesses. Payments run in the SSLCommerz sandbox, so no real money moves.
        </p>
      </Block>
      <Cta title="Ready to play?" text="Browse venues and pick a time that suits your team." to="/venues" label="Find a venue" />
    </>
  )
}
