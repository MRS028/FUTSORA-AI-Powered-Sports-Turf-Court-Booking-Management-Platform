import { useState } from 'react'
import { toast } from 'sonner'
import { RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { AdminHeader, Chips, Pager } from '@/components/admin/parts'
import { EmptyState, ErrorState } from '@/components/common/states'
import { StatusBadge } from '@/components/common/StatusBadge'
import { ApiError } from '@/api/client'
import { useAdminRefunds, useRefundActions } from '@/api/hooks'
import type { Refund } from '@/api/types'
import { money } from '@/lib/format'

const STATUSES: { value: string | undefined; label: string }[] = [
  { value: undefined, label: 'All' },
  { value: 'requested', label: 'Requested' },
  { value: 'processing', label: 'Processing' },
  { value: 'refunded', label: 'Refunded' },
  { value: 'failed', label: 'Failed' },
]

export function AdminRefundsPage() {
  const [status, setStatus] = useState<string | undefined>()
  const [page, setPage] = useState(1)
  const { data, isLoading, error, refetch } = useAdminRefunds({ status, page, size: 10 })
  const { sync, update } = useRefundActions()
  const [fixing, setFixing] = useState<Refund | null>(null)
  const [reference, setReference] = useState('')

  const fail = (e: unknown) => toast.error(e instanceof ApiError ? e.message : 'Something went wrong')

  return (
    <div>
      <AdminHeader title="Refunds" text="A refund is marked refunded only after the gateway confirms it." />
      <div className="mb-5"><Chips value={status} options={STATUSES} onChange={(value) => { setStatus(value); setPage(1) }} /></div>

      {error ? (
        <ErrorState error={error} retry={() => refetch()} />
      ) : isLoading ? (
        <Skeleton className="h-80 rounded-2xl" />
      ) : data && data.items.length > 0 ? (
        <div className="rounded-2xl border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>#</TableHead>
                <TableHead>Payment</TableHead>
                <TableHead className="text-right">Amount</TableHead>
                <TableHead>Reason</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((refund) => (
                <TableRow key={refund.id}>
                  <TableCell className="font-medium">{refund.id}</TableCell>
                  <TableCell>#{refund.payment_id}</TableCell>
                  <TableCell className="text-right font-medium">{money(refund.amount)}</TableCell>
                  <TableCell className="max-w-56 truncate text-muted-foreground">{refund.reason}</TableCell>
                  <TableCell><StatusBadge status={refund.status} /></TableCell>
                  <TableCell>
                    <div className="flex justify-end gap-1.5">
                      {(refund.status === 'requested' || refund.status === 'processing') && (
                        <>
                          <Button size="sm" variant="outline" disabled={sync.isPending} onClick={() => sync.mutate(refund.id, { onSuccess: () => toast.success('Checked with the gateway'), onError: fail })}>
                            <RefreshCw className="size-3.5" /> Check
                          </Button>
                          {refund.status === 'requested' && (
                            <Button size="sm" variant="ghost" onClick={() => { setFixing(refund); setReference('') }}>Resolve</Button>
                          )}
                        </>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <div className="px-4 pb-4"><Pager page={page} total={data.total} size={data.size} onPage={setPage} /></div>
        </div>
      ) : (
        <EmptyState title="No refunds" text="Refunds you start from Payments appear here." />
      )}

      <Dialog open={!!fixing} onOpenChange={(open) => !open && setFixing(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Resolve refund #{fixing?.id}</DialogTitle>
            <DialogDescription>
              The gateway did not answer. Look in the SSLCommerz merchant panel: if the refund went through, add its reference, otherwise mark it failed.
            </DialogDescription>
          </DialogHeader>
          <Input placeholder="Gateway reference" value={reference} onChange={(event) => setReference(event.target.value)} />
          <DialogFooter>
            <Button
              variant="destructive"
              disabled={update.isPending}
              onClick={() => fixing && update.mutate({ id: fixing.id, mark_failed: true }, { onSuccess: () => { toast.success('Marked as failed'); setFixing(null) }, onError: fail })}
            >
              Mark failed
            </Button>
            <Button
              disabled={update.isPending || !reference.trim()}
              onClick={() => fixing && update.mutate({ id: fixing.id, gateway_reference: reference.trim(), mark_failed: false }, { onSuccess: () => { toast.success('Reference saved'); setFixing(null) }, onError: fail })}
            >
              Save reference
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
