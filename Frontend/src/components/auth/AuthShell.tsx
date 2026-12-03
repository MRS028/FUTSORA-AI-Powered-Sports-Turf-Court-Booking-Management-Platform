import { LogoMark } from '@/components/brand/Logo'

export function AuthShell({ title, text, children, footer }: { title: string; text: string; children: React.ReactNode; footer: React.ReactNode }) {
  return (
    <div className="relative grid min-h-[calc(100svh-4rem)] place-items-center overflow-hidden px-4 py-12">
      <div className="bg-grid absolute inset-0" />
      <div className="absolute top-1/4 left-1/2 size-96 -translate-x-1/2 rounded-full bg-primary/15 blur-3xl" />
      <div className="glass relative w-full max-w-md rounded-3xl p-8 shadow-2xl">
        <LogoMark className="mb-5 size-11" />
        <h1 className="text-2xl font-bold">{title}</h1>
        <p className="mt-1 text-sm text-muted-foreground">{text}</p>
        <div className="mt-6">{children}</div>
        <p className="mt-6 text-center text-sm text-muted-foreground">{footer}</p>
      </div>
    </div>
  )
}
