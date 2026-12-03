import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { Bell } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { useNotifications, useReadAllNotifications, useReadNotification, useUnreadCount } from '@/api/hooks'
import type { AppNotification } from '@/api/types'
import { NotificationItem } from './parts'

// the bell in the navbar: unread count, the latest messages, and a link to all of them
export function NotificationBell() {
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const unread = useUnreadCount().data?.unread ?? 0
  const list = useNotifications({ page: 1, size: 8 }, open)
  const readOne = useReadNotification()
  const readAll = useReadAllNotifications()

  function openItem(item: AppNotification) {
    if (!item.read_at) readOne.mutate(item.id)
    setOpen(false)
    if (item.link) navigate(item.link)
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger
        render={
          <Button variant="ghost" size="icon" className="relative" aria-label={`Notifications${unread ? `, ${unread} unread` : ''}`}>
            <Bell className="size-5" />
            {unread > 0 && (
              <span className="absolute top-1 right-1 grid min-w-4 place-items-center rounded-full bg-destructive px-1 text-[10px] leading-4 font-bold text-white">
                {unread > 99 ? '99+' : unread}
              </span>
            )}
          </Button>
        }
      />
      <PopoverContent align="end" className="w-[min(22rem,calc(100vw-1.5rem))] gap-0 p-0">
        <div className="flex items-center justify-between border-b px-4 py-3">
          <p className="text-sm font-semibold">Notifications</p>
          {unread > 0 && (
            <Button variant="ghost" size="sm" className="h-7 text-xs" onClick={() => readAll.mutate()} disabled={readAll.isPending}>
              Mark all as read
            </Button>
          )}
        </div>
        <div className="max-h-96 divide-y overflow-y-auto">
          {list.data && list.data.items.length > 0 ? (
            list.data.items.map((item) => <NotificationItem key={item.id} item={item} onOpen={openItem} />)
          ) : (
            <p className="px-4 py-10 text-center text-sm text-muted-foreground">{list.isLoading ? 'Loading…' : 'You are all caught up.'}</p>
          )}
        </div>
        <div className="border-t p-2 text-center">
          <Link to="/notifications" onClick={() => setOpen(false)} className="text-xs font-medium text-primary hover:underline">
            See all notifications
          </Link>
        </div>
      </PopoverContent>
    </Popover>
  )
}
