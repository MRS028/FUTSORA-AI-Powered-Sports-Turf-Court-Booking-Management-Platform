import { useState } from 'react'
import { toast } from 'sonner'
import { Loader2, Plus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { ApiError } from '@/api/client'
import { useCourts, useCreateBooking, useCustomers, useSlots } from '@/api/hooks'
import { isoDate, money, timeOf } from '@/lib/format'

const selectClass = 'h-9 w-full rounded-lg border border-input bg-transparent px-3 text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring'

// staff book a court for a customer who walks in or calls (the server still checks the slot and the price)
export function NewBookingButton() {
  const [open, setOpen] = useState(false)
  const [customerId, setCustomerId] = useState('')
  const [courtId, setCourtId] = useState('')
  const [day, setDay] = useState(isoDate(new Date()))
  const [slotStart, setSlotStart] = useState('')
  const customers = useCustomers()
  const courts = useCourts({ size: 100 })
  const slots = useSlots(Number(courtId), day)
  const create = useCreateBooking()

  const chosen = slots.data?.find((slot) => slot.start_at === slotStart)

  function save() {
    if (!chosen) return
    create.mutate(
      { court_id: Number(courtId), start_at: chosen.start_at, end_at: chosen.end_at, user_id: Number(customerId), accepted_terms: false }, // the customer agrees to the terms in person
      {
        onSuccess: () => { toast.success('Booking created. Take the advance with "Record payment".'); setOpen(false); setSlotStart('') },
        onError: (e) => toast.error(e instanceof ApiError ? e.message : 'Could not create the booking'),
      },
    )
  }

  return (
    <>
      <Button onClick={() => setOpen(true)}><Plus className="size-4" /> New booking</Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader><DialogTitle>New booking</DialogTitle><DialogDescription>For a customer who walks in or calls.</DialogDescription></DialogHeader>
          <div className="space-y-3">
            <div className="space-y-1.5">
              <Label>Customer</Label>
              <select className={selectClass} value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
                <option value="">Choose a customer</option>
                {customers.data?.items.map((c) => <option key={c.id} value={c.id}>{c.name} · {c.phone}</option>)}
              </select>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label>Court</Label>
                <select className={selectClass} value={courtId} onChange={(e) => { setCourtId(e.target.value); setSlotStart('') }}>
                  <option value="">Choose a court</option>
                  {courts.data?.items.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div className="space-y-1.5">
                <Label>Date</Label>
                <Input type="date" value={day} min={isoDate(new Date())} onChange={(e) => { setDay(e.target.value); setSlotStart('') }} />
              </div>
            </div>
            {courtId && (
              <div className="space-y-1.5">
                <Label>Free slot (90 minutes)</Label>
                {slots.isLoading ? <Loader2 className="size-4 animate-spin" /> : (
                  <div className="flex flex-wrap gap-2">
                    {slots.data?.filter((s) => s.is_available).map((s) => (
                      <button
                        key={s.start_at}
                        type="button"
                        onClick={() => setSlotStart(s.start_at)}
                        className={`rounded-lg border px-3 py-1.5 text-xs transition-colors ${slotStart === s.start_at ? 'border-primary bg-primary text-primary-foreground' : 'hover:border-primary/50'}`}
                      >
                        {timeOf(s.start_at)} - {timeOf(s.end_at)} · {money(s.price)}
                      </button>
                    ))}
                    {slots.data && slots.data.every((s) => !s.is_available) && <p className="text-sm text-muted-foreground">No free slot on this day.</p>}
                  </div>
                )}
              </div>
            )}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
            <Button onClick={save} disabled={!customerId || !chosen || create.isPending}>
              {create.isPending && <Loader2 className="size-4 animate-spin" />} Create booking
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  )
}
