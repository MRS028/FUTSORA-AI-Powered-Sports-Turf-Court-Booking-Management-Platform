import { Link } from 'react-router'
import { motion } from 'framer-motion'
import { ArrowRight, CalendarCheck, CreditCard, ShieldCheck, Sparkles, Zap } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { CardGridSkeleton, CourtCard } from '@/components/common/cards'
import { useCourts, useVenues } from '@/api/hooks'

const fade = (delay = 0) => ({
  initial: { opacity: 0, y: 18 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.55, delay, ease: 'easeOut' as const },
})

const features = [
  { icon: CalendarCheck, title: 'Live availability', text: 'See free slots and exact prices before you book. No phone calls, no waiting.' },
  { icon: ShieldCheck, title: 'No double bookings', text: 'The database itself refuses overlapping bookings, even when two people tap at once.' },
  { icon: CreditCard, title: 'Secure payment', text: 'Pay the advance online with SSLCommerz. We never see or store your card details.' },
  { icon: Sparkles, title: 'AI assistant', text: 'Ask in Bangla or English about slots, prices, refunds and venue rules.' },
]

const steps = [
  { n: '01', title: 'Pick a court', text: 'Browse venues and sports near you.' },
  { n: '02', title: 'Choose a slot', text: 'Select your day and time, see the price.' },
  { n: '03', title: 'Pay the advance', text: 'Confirm instantly with a secure payment.' },
  { n: '04', title: 'Play', text: 'Show up and enjoy the game.' },
]

function MockSlots() {
  const times = ['17:00', '18:00', '19:00', '20:00', '21:00', '22:00']
  const taken = new Set(['18:00', '21:00'])
  return (
    <div className="glass relative w-full max-w-sm rounded-3xl p-5 shadow-2xl">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <p className="text-xs text-muted-foreground">Tonight</p>
          <p className="font-display text-lg font-semibold">Futsal Court A</p>
        </div>
        <span className="rounded-full bg-primary/15 px-2.5 py-1 text-xs font-semibold text-primary">Live</span>
      </div>
      <div className="grid grid-cols-3 gap-2">
        {times.map((time) => (
          <div
            key={time}
            className={
              taken.has(time)
                ? 'rounded-xl border bg-muted/40 py-2.5 text-center text-sm text-muted-foreground line-through'
                : time === '19:00'
                  ? 'rounded-xl bg-primary py-2.5 text-center text-sm font-semibold text-primary-foreground'
                  : 'rounded-xl border py-2.5 text-center text-sm'
            }
          >
            {time}
          </div>
        ))}
      </div>
      <div className="mt-4 flex items-center justify-between rounded-xl bg-muted/50 px-4 py-3">
        <span className="text-sm text-muted-foreground">1 slot · 19:00</span>
        <span className="font-display text-lg font-bold">৳1,800</span>
      </div>
    </div>
  )
}

export function LandingPage() {
  const courts = useCourts({ size: 3 })
  const venues = useVenues({ size: 1 })

  return (
    <div>
      {/* hero */}
      <section className="relative overflow-hidden">
        <div className="bg-grid absolute inset-0" />
        <div className="absolute -top-24 left-1/2 size-[34rem] -translate-x-1/2 rounded-full bg-primary/20 blur-[110px]" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 py-20 sm:px-6 lg:grid-cols-2 lg:py-28">
          <div>
            <motion.div {...fade()} className="mb-6 inline-flex items-center gap-2 rounded-full border bg-card/60 px-3.5 py-1.5 text-xs font-medium backdrop-blur">
              <Zap className="size-3.5 text-primary" /> Futsal · Cricket · Badminton
            </motion.div>
            <motion.h1 {...fade(0.08)} className="text-5xl leading-[1.05] font-bold md:text-6xl lg:text-7xl">
              Book your court.
              <br />
              <span className="text-gradient">Own the game.</span>
            </motion.h1>
            <motion.p {...fade(0.16)} className="mt-6 max-w-lg text-lg text-muted-foreground">
              Live availability, instant confirmation and secure online payment for sports turfs and
              courts. Ask our AI assistant anything, in Bangla or English.
            </motion.p>
            <motion.div {...fade(0.24)} className="mt-9 flex flex-wrap gap-3">
              <Button size="lg" className="h-12 px-7 text-base" render={<Link to="/courts" />}>
                Find a court <ArrowRight className="size-4" />
              </Button>
              <Button size="lg" variant="outline" className="h-12 px-7 text-base" render={<Link to="/venues" />}>
                Browse venues
              </Button>
            </motion.div>
            <motion.dl {...fade(0.32)} className="mt-12 grid max-w-md grid-cols-3 gap-6">
              {[
                [venues.data ? String(venues.data.total) : '–', 'Venues'],
                [courts.data ? String(courts.data.total) : '–', 'Courts'],
                ['24/7', 'Online booking'],
              ].map(([value, label]) => (
                <div key={label}>
                  <dt className="font-display text-3xl font-bold">{value}</dt>
                  <dd className="text-sm text-muted-foreground">{label}</dd>
                </div>
              ))}
            </motion.dl>
          </div>
          <motion.div {...fade(0.2)} className="flex justify-center lg:justify-end">
            <MockSlots />
          </motion.div>
        </div>
      </section>

      {/* features */}
      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6">
        <div className="mx-auto mb-12 max-w-2xl text-center">
          <h2 className="text-3xl font-bold md:text-4xl">Built for players and venue owners</h2>
          <p className="mt-3 text-muted-foreground">Everything from finding a slot to getting paid, in one place.</p>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {features.map(({ icon: Icon, title, text }) => (
            <div key={title} className="rounded-2xl border bg-card p-6 transition-colors hover:border-primary/40">
              <div className="mb-4 grid size-11 place-items-center rounded-xl bg-primary/10 text-primary">
                <Icon className="size-5" />
              </div>
              <h3 className="font-semibold">{title}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* featured courts */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="mb-8 flex items-end justify-between">
          <div>
            <h2 className="text-3xl font-bold md:text-4xl">Popular courts</h2>
            <p className="mt-2 text-muted-foreground">Open for booking right now.</p>
          </div>
          <Button variant="ghost" render={<Link to="/courts" />}>
            View all <ArrowRight className="size-4" />
          </Button>
        </div>
        {courts.isLoading ? (
          <CardGridSkeleton count={3} />
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {courts.data?.items.map((court) => <CourtCard key={court.id} court={court} />)}
          </div>
        )}
      </section>

      {/* steps */}
      <section className="mx-auto max-w-7xl px-4 py-24 sm:px-6">
        <h2 className="mb-12 text-center text-3xl font-bold md:text-4xl">How it works</h2>
        <div className="grid gap-5 md:grid-cols-4">
          {steps.map((step) => (
            <div key={step.n} className="relative rounded-2xl border bg-card p-6">
              <span className="font-display text-4xl font-bold text-primary/30">{step.n}</span>
              <h3 className="mt-3 font-semibold">{step.title}</h3>
              <p className="mt-1.5 text-sm text-muted-foreground">{step.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* call to action */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="relative overflow-hidden rounded-3xl border bg-card px-8 py-14 text-center">
          <div className="bg-grid absolute inset-0 opacity-70" />
          <div className="absolute inset-x-0 -bottom-32 mx-auto size-80 rounded-full bg-primary/25 blur-3xl" />
          <div className="relative">
            <h2 className="text-3xl font-bold md:text-4xl">Ready for your next match?</h2>
            <p className="mx-auto mt-3 max-w-md text-muted-foreground">Create a free account and book in under a minute.</p>
            <Button size="lg" className="mt-7 h-12 px-8 text-base" render={<Link to="/register" />}>
              Get started <ArrowRight className="size-4" />
            </Button>
          </div>
        </div>
      </section>
    </div>
  )
}
