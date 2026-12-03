import { useRef } from 'react'
import { toast } from 'sonner'
import { ImagePlus, Loader2, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { ApiError } from '@/api/client'
import { useUploadImage } from '@/api/hooks'

const MAX_MB = 5

// pick a photo, it is sent to the server (which stores it on Cloudinary) and we keep the returned address
export function ImageField({ value, onChange }: { value: string; onChange: (url: string) => void }) {
  const upload = useUploadImage()
  const input = useRef<HTMLInputElement>(null)

  function pick(file: File | undefined) {
    if (!file) return
    if (file.size > MAX_MB * 1024 * 1024) return toast.error(`The image must be smaller than ${MAX_MB} MB`)
    upload.mutate(file, {
      onSuccess: (result) => onChange(result.url),
      onError: (e) => toast.error(e instanceof ApiError ? e.message : 'Upload failed'),
    })
  }

  return (
    <div className="space-y-1.5">
      <Label>Photo</Label>
      <div className="flex items-center gap-3">
        {value ? (
          <img src={value} alt="" className="h-16 w-24 rounded-lg border object-cover" />
        ) : (
          <div className="grid h-16 w-24 place-items-center rounded-lg border border-dashed text-muted-foreground"><ImagePlus className="size-5" /></div>
        )}
        <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => { pick(e.target.files?.[0]); e.target.value = '' }} />
        <Button type="button" size="sm" variant="outline" disabled={upload.isPending} onClick={() => input.current?.click()}>
          {upload.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <ImagePlus className="size-3.5" />} {value ? 'Change' : 'Upload'}
        </Button>
        {value && <Button type="button" size="icon-sm" variant="ghost" aria-label="Remove photo" onClick={() => onChange('')}><Trash2 className="size-3.5" /></Button>}
      </div>
    </div>
  )
}
