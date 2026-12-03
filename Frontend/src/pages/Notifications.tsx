import { useState } from 'react'
import { useNavigate } from 'react-router'
import { CheckCheck } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { EmptyState, ErrorState } from '@/components/common/states'
import { Pager } from '@/components/admin/parts'
import { NotificationItem } from '@/components/notifications/parts'
import { useNotifications, useReadAllNotifications, useReadNotification, useUnreadCount } from '@/api/hooks'
import type { AppNotification } from '@/api/types'
import { cn } from '@/lib/utils'

export function NotificationsPage() {
  const [unreadOnly, setUnreadOnly] = useState(false)
  const [page, setPage] = useState(1)
  const navigate = useNavigate()
  const list = useNotifications({ unread_only: unreadOnly, page, size: 15 })
  const unread = useUnreadCount().data?.unread ?? 0
  const readOne = useReadNotification()
  const readAll = useReadAllNotifications()

  function openItem(item: AppNotification) {
    if (!item.read_at) readOne.mutate(item.id)
    if (item.link) navigate(item.link)
  }

  const tab = (active: boolean) =>
    cn('rounded-full px-4 py-1.5 text-sm font-medium transition-colors', active ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground hover:text-foreground')

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold">Notifications</h1>
          <p className="text-sm text-muted-foreground">{unread > 0 ? `${unread} unread` : 'Everything is read'}</p>
        </div>
        <Button variant="outline" size="sm" onClick={() => readAll.mutate()} disabled={unread === 0 || readAll.isPending}>
          <CheckCheck className="size-4" /> Mark all as read
        </Button>
      </div>

      <div className="mb-4 flex gap-2">
        <button type="button" className={tab(!unreadOnly)} onClick={() => { setUnreadOnly(false); setPage(1) }}>All</button>
        <button type="button" className={tab(unreadOnly)} onClick={() => { setUnreadOnly(true); setPage(1) }}>Unread</button>
      </div>

      {list.error ? (
        <ErrorState error={list.error} retry={() => list.refetch()} />
      ) : list.isLoading ? (
        <Skeleton className="h-72 rounded-2xl" />
      ) : list.data && list.data.items.length > 0 ? (
        <div className="overflow-hidden rounded-2xl border bg-card">
          <div className="divide-y">
            {list.data.items.map((item) => <NotificationItem key={item.id} item={item} onOpen={openItem} />)}
          </div>
          <div className="px-4 pb-4"><Pager page={page} total={list.data.total} size={list.data.size} onPage={setPage} /></div>
        </div>
      ) : (
        <EmptyState title={unreadOnly ? 'No unread notifications' : 'No notifications yet'} text="Updates about your bookings and payments will show up here." />
      )}
    </div>
  )
}
