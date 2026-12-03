import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { ArrowRight } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'

// the top of every information page
export function InfoHero({ eyebrow, title, text }: { eyebrow: string; title: string; text: string }) {
  return (
    <section className="relative overflow-hidden border-b">
      <div className="bg-grid absolute inset-0 opacity-70" />
      <div className="absolute -top-20 left-1/2 size-[28rem] -translate-x-1/2 rounded-full bg-primary/15 blur-[100px]" />
      <div className="relative mx-auto max-w-4xl px-4 py-14 text-center sm:px-6 sm:py-20">
        <p className="mb-3 text-xs font-semibold tracking-widest text-primary uppercase">{eyebrow}</p>
        <h1 className="text-3xl leading-tight font-bold sm:text-5xl">{title}</h1>
        <p className="mx-auto mt-4 max-w-2xl text-base text-muted-foreground sm:text-lg">{text}</p>
      </div>
    </section>
  )
}

export function Block({ title, text, children, className = '' }: { title?: string; text?: string; children: ReactNode; className?: string }) {
  return (
    <section className={`mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-14 ${className}`}>
      {title && <h2 className="text-2xl font-bold sm:text-3xl">{title}</h2>}
      {text && <p className="mt-2 max-w-2xl text-muted-foreground">{text}</p>}
      <div className={title ? 'mt-8' : ''}>{children}</div>
    </section>
  )
}

export function IconCard({ icon: Icon, title, text }: { icon: LucideIcon; title: string; text: string }) {
  return (
    <div className="rounded-2xl border bg-card p-5 transition-colors hover:border-primary/40">
      <div className="mb-4 grid size-11 place-items-center rounded-xl bg-primary/10 text-primary">
        <Icon className="size-5" />
      </div>
      <h3 className="font-semibold">{title}</h3>
      <p className="mt-1.5 text-sm text-muted-foreground">{text}</p>
    </div>
  )
}

export function Cta({ title, text, to, label }: { title: string; text: string; to: string; label: string }) {
  return (
    <div className="mx-auto my-6 max-w-6xl px-4 sm:px-6">
      <div className="relative overflow-hidden rounded-3xl border bg-card p-8 text-center sm:p-12">
        <div className="bg-grid absolute inset-0 opacity-50" />
        <div className="relative">
          <h2 className="text-2xl font-bold sm:text-3xl">{title}</h2>
          <p className="mx-auto mt-2 max-w-xl text-muted-foreground">{text}</p>
          <Button size="lg" className="mt-6" render={<Link to={to} />}>
            {label} <ArrowRight className="size-4" />
          </Button>
        </div>
      </div>
    </div>
  )
}

// plain text pages (terms, privacy)
export function Legal({ children, updated }: { children: ReactNode; updated: string }) {
  return (
    <article className="mx-auto max-w-3xl px-4 py-10 sm:px-6 sm:py-14 [&_h2]:mt-8 [&_h2]:mb-2 [&_h2]:text-xl [&_h2]:font-bold [&_li]:ml-5 [&_li]:list-disc [&_li]:text-muted-foreground [&_p]:leading-relaxed [&_p]:text-muted-foreground [&_ul]:mt-2 [&_ul]:space-y-1.5">
      <p className="mb-6 rounded-xl border border-warning/30 bg-warning/10 px-4 py-3 text-sm">
        FUTSORA is a university project. This page is a plain-language demo text, not legal advice, and is not an agreement with a real business.
      </p>
      {children}
      <p className="mt-10 text-xs text-muted-foreground">Last updated: {updated}</p>
    </article>
  )
}
