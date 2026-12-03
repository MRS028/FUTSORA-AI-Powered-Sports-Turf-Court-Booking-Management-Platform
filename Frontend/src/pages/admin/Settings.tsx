import { useState } from 'react'
import { toast } from 'sonner'
import { Check, Loader2, RotateCcw, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { AdminHeader, Panel } from '@/components/admin/parts'
import { ErrorState } from '@/components/common/states'
import { ApiError } from '@/api/client'
import { useAdminSettings, useSaveSettings, useSystemStatus } from '@/api/hooks'
import type { SettingItem } from '@/api/types'

type Setting = SettingItem
type Value = string | number | boolean

const GROUPS: { id: string; title: string; text: string }[] = [
  { id: 'ai', title: 'AI assistant', text: 'Changes apply to the next question. The API key is only set on the server, never here.' },
  { id: 'booking', title: 'Bookings', text: 'Rules for new bookings.' },
  { id: 'accounts', title: 'Accounts', text: 'Who can create an account.' },
]

function SettingRow({ item, onSave, saving }: { item: Setting; onSave: (value: Value | null) => void; saving: boolean }) {
  const [draft, setDraft] = useState<Value>(item.value as Value)
  const [seen, setSeen] = useState(item.value)
  // take the saved value in when the server answers
  if (seen !== item.value) { setSeen(item.value); setDraft(item.value as Value) }
  const changed = draft !== item.value

  return (
    <div className="flex flex-col gap-3 py-4 sm:flex-row sm:items-start sm:justify-between">
      <div className="max-w-md">
        <Label className="text-sm font-medium">{item.label}</Label>
        <p className="mt-1 text-xs text-muted-foreground">{item.description}</p>
      </div>
      <div className="flex flex-col items-stretch gap-2 sm:w-80">
        {item.kind === 'bool' ? (
          <Switch checked={draft as boolean} disabled={saving} onCheckedChange={(value) => { setDraft(value); onSave(value) }} />
        ) : item.kind === 'int' || item.kind === 'float' ? (
          <Input type="number" step={item.kind === 'float' ? 0.01 : 1} min={item.minimum ?? undefined} max={item.maximum ?? undefined} value={String(draft)} onChange={(e) => setDraft(Number(e.target.value))} />
        ) : (item.max_length ?? 0) > 200 ? (
          <Textarea rows={4} maxLength={item.max_length ?? undefined} value={String(draft)} onChange={(e) => setDraft(e.target.value)} />
        ) : (
          <Input maxLength={item.max_length ?? undefined} value={String(draft)} onChange={(e) => setDraft(e.target.value)} />
        )}
        {item.kind !== 'bool' && (
          <div className="flex gap-2">
            <Button size="sm" disabled={!changed || saving} onClick={() => onSave(draft)}>
              {saving && <Loader2 className="size-3.5 animate-spin" />} Save
            </Button>
            {!item.is_default && (
              <Button size="sm" variant="ghost" disabled={saving} onClick={() => onSave(null)}><RotateCcw className="size-3.5" /> Use default</Button>
            )}
          </div>
        )}
        {item.kind === 'bool' && !item.is_default && (
          <button className="self-start text-xs text-muted-foreground underline" onClick={() => onSave(null)}>Use default</button>
        )}
      </div>
    </div>
  )
}

function StatusRow({ label, ok, note }: { label: string; ok: boolean; note?: string }) {
  return (
    <li className="flex items-center justify-between py-2.5 text-sm">
      <span>{label}</span>
      <span className={ok ? 'inline-flex items-center gap-1 text-success' : 'inline-flex items-center gap-1 text-muted-foreground'}>
        {ok ? <Check className="size-4" /> : <X className="size-4" />}{note ?? (ok ? 'Set up' : 'Not set')}
      </span>
    </li>
  )
}

export function AdminSettingsPage() {
  const settings = useAdminSettings()
  const status = useSystemStatus()
  const save = useSaveSettings()
  const [saving, setSaving] = useState<string | null>(null)

  function saveOne(key: string, value: Value | null) {
    setSaving(key)
    save.mutate({ [key]: value }, {
      onSuccess: () => toast.success('Saved'),
      onError: (e) => toast.error(e instanceof ApiError ? e.message : 'Could not save'),
      onSettled: () => setSaving(null),
    })
  }

  return (
    <div className="space-y-6">
      <AdminHeader title="Settings" text="Change how the assistant, bookings and sign up work without touching the server." />

      {settings.error ? (
        <ErrorState error={settings.error} retry={() => settings.refetch()} />
      ) : settings.isLoading || !settings.data ? (
        <Skeleton className="h-96 rounded-2xl" />
      ) : (
        GROUPS.map((group) => (
          <Panel key={group.id} title={group.title} description={group.text}>
            <div className="divide-y">
              {settings.data.filter((item) => item.group === group.id).map((item) => (
                <SettingRow key={item.key} item={item} saving={saving === item.key} onSave={(value) => saveOne(item.key, value)} />
              ))}
            </div>
          </Panel>
        ))
      )}

      <Panel title="System status" description="What the server has set up. Keys and passwords are never shown.">
        {status.data ? (
          <ul className="divide-y">
            <StatusRow label="Environment" ok note={status.data.environment} />
            <StatusRow label={`AI model provider${status.data.llm_provider ? ` (${status.data.llm_provider})` : ''}`} ok={status.data.llm_configured} />
            <StatusRow label="Venue rules search (embedding service)" ok={status.data.embedding_configured} />
            <StatusRow label="Email (SMTP)" ok={status.data.email_configured} />
            <StatusRow label="Payments (SSLCommerz)" ok={status.data.payments_configured} note={status.data.payments_configured ? status.data.payments_mode : undefined} />
            <StatusRow label="Picture storage (Cloudinary)" ok={status.data.storage_configured} />
            <StatusRow label="Website address for links" ok={!!status.data.frontend_url} note={status.data.frontend_url ?? undefined} />
          </ul>
        ) : (
          <Skeleton className="h-40" />
        )}
      </Panel>
    </div>
  )
}
