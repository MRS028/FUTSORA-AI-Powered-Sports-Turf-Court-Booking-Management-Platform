import { Banknote, Bell, CalendarCheck, Percent, RotateCcw } from 'lucide-react'
import type { AppNotification } from '@/api/types'
import { cn } from '@/lib/utils'
import { timeAgo } from '@/lib/format'

const ICONS: Record<string, typeof Bell> = {
  booking: CalendarCheck,
  payment: Banknote,
  refund: RotateCcw,
  membership: Percent,
}

// one message; unread ones have a dot and a tinted background
export function NotificationItem({ item, onOpen }: { item: AppNotification; onOpen: (item: AppNotification) => void }) {
  const Icon = ICONS[item.kind] ?? Bell
  const unread = !item.read_at
  return (
    <button
      type="button"
      onClick={() => onOpen(item)}
      className={cn(
        'flex w-full items-start gap-3 px-4 py-3 text-left transition-colors hover:bg-muted/60',
        unread && 'bg-primary/5',
      )}
    >
      <span className="mt-0.5 grid size-8 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
        <Icon className="size-4" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="flex items-center justify-between gap-2">
          <span className={cn('truncate text-sm', unread ? 'font-semibold' : 'font-medium')}>{item.title}</span>
          <span className="shrink-0 text-[11px] text-muted-foreground">{timeAgo(item.created_at)}</span>
        </span>
        <span className="mt-0.5 line-clamp-3 block text-xs text-muted-foreground">{item.body}</span>
      </span>
      {unread && <span className="mt-2 size-2 shrink-0 rounded-full bg-primary" aria-label="Unread" />}
    </button>
  )
}
