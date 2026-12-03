import { useState } from 'react'
import { toast } from 'sonner'
import { Check, Mail, RotateCcw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { AdminHeader, Chips, Pager } from '@/components/admin/parts'
import { EmptyState, ErrorState } from '@/components/common/states'
import { StatusBadge } from '@/components/common/StatusBadge'
import { ApiError } from '@/api/client'
import { useAdminMessages, useSetMessageStatus } from '@/api/hooks'
import { dayOf, timeOf } from '@/lib/format'

const FILTERS: { value: string | undefined; label: string }[] = [
  { value: 'new', label: 'New' },
  { value: 'handled', label: 'Handled' },
  { value: undefined, label: 'All' },
]

export function AdminMessagesPage() {
  const [status, setStatus] = useState<string | undefined>('new')
  const [page, setPage] = useState(1)
  const { data, isLoading, error, refetch } = useAdminMessages({ status, page, size: 10 })
  const setMessageStatus = useSetMessageStatus()

  function mark(id: number, next: 'new' | 'handled') {
    setMessageStatus.mutate({ id, status: next }, {
      onError: (e) => toast.error(e instanceof ApiError ? e.message : 'Could not update the message'),
    })
  }

  return (
    <div>
      <AdminHeader title="Messages" text="Messages from the public contact form. Reply by email, then mark them handled." />
      <div className="mb-5"><Chips value={status} options={FILTERS} onChange={(value) => { setStatus(value); setPage(1) }} /></div>

      {error ? (
        <ErrorState error={error} retry={() => refetch()} />
      ) : isLoading ? (
        <Skeleton className="h-72 rounded-2xl" />
      ) : data && data.items.length > 0 ? (
        <div className="space-y-3">
          {data.items.map((item) => (
            <article key={item.id} className="rounded-2xl border bg-card p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <h3 className="font-semibold break-words">{item.subject}</h3>
                  <p className="text-xs text-muted-foreground">
                    {item.name} · {item.email} · {dayOf(item.created_at)} {timeOf(item.created_at)}
                    {item.user_id ? ' · signed-in user' : ''}
                  </p>
                </div>
                <StatusBadge status={item.status} />
              </div>
              {/* plain text only: React escapes it, so nothing typed in the form can run */}
              <p className="mt-3 text-sm whitespace-pre-line break-words">{item.message}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Button size="sm" variant="outline" render={<a href={`mailto:${item.email}?subject=${encodeURIComponent(`Re: ${item.subject}`)}`} />}>
                  <Mail className="size-3.5" /> Reply by email
                </Button>
                {item.status === 'new' ? (
                  <Button size="sm" onClick={() => mark(item.id, 'handled')} disabled={setMessageStatus.isPending}><Check className="size-3.5" /> Mark handled</Button>
                ) : (
                  <Button size="sm" variant="ghost" onClick={() => mark(item.id, 'new')} disabled={setMessageStatus.isPending}><RotateCcw className="size-3.5" /> Reopen</Button>
                )}
              </div>
            </article>
          ))}
          <Pager page={page} total={data.total} size={data.size} onPage={setPage} />
        </div>
      ) : (
        <EmptyState title={status === 'new' ? 'No new messages' : 'No messages'} text="Messages from the contact form appear here." />
      )}
    </div>
  )
}
