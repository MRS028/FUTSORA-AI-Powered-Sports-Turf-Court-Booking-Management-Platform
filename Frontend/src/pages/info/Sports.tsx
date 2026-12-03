import { Link } from 'react-router'
import { ArrowRight, Dumbbell, Footprints, Trophy, Zap } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Block, Cta, InfoHero } from '@/components/info/parts'

const sports: { id: string; icon: LucideIcon; name: string; players: string; text: string; tips: string[] }[] = [
  { id: 'futsal', icon: Zap, name: 'Futsal', players: '5 vs 5 (up to 12 players)', text: 'Fast small-sided football on a compact artificial turf. Quick passes, lots of goals.', tips: ['Flat-soled or turf shoes', 'Shin guards recommended', 'Most popular in the evening'] },
  { id: 'football', icon: Footprints, name: 'Football', players: '11 vs 11 (up to 22 players)', text: 'Full-size grounds for matches, club practice and tournaments.', tips: ['Book more slots for a full match', 'Studs depend on the surface', 'Check the venue terms'] },
  { id: 'cricket', icon: Trophy, name: 'Cricket', players: 'Teams or net practice', text: 'Turfs and practice nets for batters and bowlers, from casual games to coaching.', tips: ['Bring your own kit unless the venue lends it', 'Mornings are cooler', 'Ask the venue about balls allowed'] },
  { id: 'badminton', icon: Dumbbell, name: 'Badminton', players: '2 or 4 players', text: 'Indoor courts with good lighting and flooring. Singles or doubles.', tips: ['Non-marking indoor shoes', 'Some venues rent rackets', 'Book weekday evenings early'] },
]

export function SportsPage() {
  return (
    <>
      <InfoHero eyebrow="Sports guide" title="Four sports, one place to book" text="Not sure which court is right for your group? Here is a quick guide." />
      <Block>
        <div className="grid gap-5 md:grid-cols-2">
          {sports.map(({ id, icon: Icon, name, players, text, tips }) => (
            <article key={id} className="flex flex-col rounded-2xl border bg-card p-6 transition-colors hover:border-primary/40">
              <div className="flex items-center gap-3">
                <div className="grid size-12 place-items-center rounded-xl bg-primary/10 text-primary"><Icon className="size-6" /></div>
                <div>
                  <h2 className="text-xl font-bold">{name}</h2>
                  <p className="text-xs text-muted-foreground">{players}</p>
                </div>
              </div>
              <p className="mt-4 text-muted-foreground">{text}</p>
              <ul className="mt-4 space-y-1.5 text-sm text-muted-foreground">
                {tips.map((tip) => <li key={tip} className="flex gap-2"><span className="text-primary">•</span>{tip}</li>)}
              </ul>
              <Link to={`/courts?sport=${id}`} className="mt-5 inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline">
                See {name.toLowerCase()} courts <ArrowRight className="size-4" />
              </Link>
            </article>
          ))}
        </div>
      </Block>
      <Cta title="Pick your game" text="Filter courts by sport and price." to="/courts" label="Browse courts" />
    </>
  )
}
