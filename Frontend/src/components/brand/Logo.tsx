import { Link } from 'react-router'

export function LogoMark({ className = 'size-8' }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden>
      <rect width="64" height="64" rx="16" className="fill-primary" />
      <circle cx="32" cy="32" r="17" fill="none" strokeWidth="4" className="stroke-primary-foreground" />
      <path d="M15 32h34M32 15v34" strokeWidth="4" strokeLinecap="round" className="stroke-primary-foreground" />
    </svg>
  )
}

export function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2.5">
      <LogoMark />
      <span className="font-display text-xl font-bold tracking-tight">FUTSORA</span>
    </Link>
  )
}
