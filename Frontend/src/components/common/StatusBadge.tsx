import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

// one colour per meaning: green = good, amber = waiting, red = problem, grey = finished
const TONE: Record<string, string> = {
  confirmed: 'bg-success/15 text-success',
  completed: 'bg-primary/15 text-primary',
  paid: 'bg-success/15 text-success',
  refunded: 'bg-chart-2/15 text-chart-2',
  partially_refunded: 'bg-chart-2/15 text-chart-2',
  pending: 'bg-warning/15 text-warning',
  processing: 'bg-warning/15 text-warning',
  requested: 'bg-warning/15 text-warning',
  cancelled: 'bg-muted text-muted-foreground',
  failed: 'bg-destructive/15 text-destructive',
  no_show: 'bg-destructive/15 text-destructive',
}

export function StatusBadge({ status, className }: { status: string; className?: string }) {
  return (
    <Badge variant="outline" className={cn('border-transparent capitalize', TONE[status] ?? 'bg-muted', className)}>
      {status.replace('_', ' ')}
    </Badge>
  )
}
