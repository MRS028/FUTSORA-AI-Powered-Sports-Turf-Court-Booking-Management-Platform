import { Link } from 'react-router'
import { ArrowUpRight, Clock, Goal, MapPin, Trophy, Users, Zap } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { Court, Venue } from '@/api/types'
import { Badge } from '@/components/ui/badge'
import { clock, money, sportLabel } from '@/lib/format'

// no photos in the demo data, so every sport gets its own colourful "cover"
const SPORT_STYLE: Record<string, { icon: LucideIcon; cover: string }> = {
  football: { icon: Goal, cover: 'from-emerald-500/30 via-emerald-500/10 to-transparent' },
  futsal: { icon: Goal, cover: 'from-lime-400/30 via-lime-400/10 to-transparent' },
  cricket: { icon: Trophy, cover: 'from-amber-400/30 via-amber-400/10 to-transparent' },
  badminton: { icon: Zap, cover: 'from-sky-400/30 via-sky-400/10 to-transparent' },
}

export function sportStyle(sport: string) {
  return SPORT_STYLE[sport] ?? SPORT_STYLE.football
}

export function SportCover({ sport, image, className = 'h-36' }: { sport: string; image?: string | null; className?: string }) {
  const { icon: Icon, cover } = sportStyle(sport)
  // a real photo (from Cloudinary) wins over the drawn cover
  if (image) return <img src={image} alt="" loading="lazy" className={`w-full object-cover ${className}`} />
  return (
    <div className={`relative overflow-hidden bg-gradient-to-br ${cover} ${className}`}>
      <div className="bg-grid absolute inset-0 opacity-60" />
      <Icon className="absolute right-4 bottom-3 size-16 text-foreground/15" strokeWidth={1.2} />
    </div>
  )
}

export function CourtCard({ court, venueName }: { court: Court; venueName?: string }) {
  return (
    <Link
      to={`/courts/${court.id}`}
      className="group overflow-hidden rounded-2xl border bg-card transition-all hover:-translate-y-1 hover:border-primary/40 hover:shadow-xl hover:shadow-primary/5"
    >
      <SportCover sport={court.sport_type} image={court.image_url} />
      <div className="space-y-3 p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-lg font-semibold leading-tight">{court.name}</h3>
            {venueName && <p className="mt-0.5 text-sm text-muted-foreground">{venueName}</p>}
          </div>
          <ArrowUpRight className="size-5 shrink-0 text-muted-foreground transition-colors group-hover:text-primary" />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="secondary">{sportLabel(court.sport_type)}</Badge>
          <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
            <Users className="size-3.5" /> {court.capacity} players
          </span>
        </div>
        <div className="flex items-end justify-between border-t pt-3">
          <span className="text-xs text-muted-foreground">From</span>
          <span className="font-display text-xl font-bold text-primary">
            {money(court.base_price)}
            <span className="text-xs font-normal text-muted-foreground"> / slot</span>
          </span>
        </div>
      </div>
    </Link>
  )
}

export function VenueCard({ venue }: { venue: Venue }) {
  return (
    <Link
      to={`/venues/${venue.id}`}
      className="group overflow-hidden rounded-2xl border bg-card p-5 transition-all hover:-translate-y-1 hover:border-primary/40 hover:shadow-xl hover:shadow-primary/5"
    >
      {venue.image_url && <img src={venue.image_url} alt="" loading="lazy" className="-mx-5 -mt-5 mb-4 h-36 w-[calc(100%+2.5rem)] rounded-t-2xl object-cover" />}
      <div className="mb-4 flex items-center justify-between">
        <div className="grid size-11 place-items-center rounded-xl bg-primary/10 text-primary">
          <MapPin className="size-5" />
        </div>
        <ArrowUpRight className="size-5 text-muted-foreground transition-colors group-hover:text-primary" />
      </div>
      <h3 className="text-lg font-semibold">{venue.name}</h3>
      <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">{venue.address}</p>
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Badge variant="secondary">{venue.area}</Badge>
        <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
          <Clock className="size-3.5" /> {clock(venue.open_time)} - {clock(venue.close_time)}
        </span>
      </div>
    </Link>
  )
}

export function CardGridSkeleton({ count = 6 }: { count?: number }) {
  return (
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: count }, (_, index) => (
        <div key={index} className="h-64 animate-pulse rounded-2xl border bg-muted/40" />
      ))}
    </div>
  )
}
