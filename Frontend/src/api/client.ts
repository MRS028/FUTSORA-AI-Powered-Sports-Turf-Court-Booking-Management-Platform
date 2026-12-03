import { useAuth } from '@/stores/auth'

// Same shape as every error of the backend: {"error": {"code", "message", "details"?}}
// empty in development (Vite proxy), the backend address when the site is deployed separately
const API_ORIGIN = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

export class ApiError extends Error {
  status: number
  code: string
  details?: { field?: string; message?: string }[]

  constructor(status: number, code: string, message: string, details?: ApiError['details']) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

type Scalar = string | number | boolean
type Query = Record<string, Scalar | Scalar[] | undefined | null>

interface Options {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'
  query?: Query
  body?: unknown
  signal?: AbortSignal
}

function buildUrl(path: string, query?: Query) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query ?? {})) {
    if (Array.isArray(value)) value.forEach((item) => params.append(key, String(item))) // ?ids=1&ids=2
    else if (value !== undefined && value !== null && value !== '') params.set(key, String(value))
  }
  const text = params.toString()
  return `${API_ORIGIN}/api/v1${path}${text ? `?${text}` : ''}`
}

export async function api<T>(path: string, options: Options = {}): Promise<T> {
  const { token, logout } = useAuth.getState()
  const headers: Record<string, string> = {}
  const isForm = options.body instanceof FormData // the browser sets the multipart header itself
  if (options.body !== undefined && !isForm) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  let response: Response
  try {
    response = await fetch(buildUrl(path, options.query), {
      method: options.method ?? 'GET',
      headers,
      body: options.body === undefined ? undefined : isForm ? (options.body as FormData) : JSON.stringify(options.body),
      signal: options.signal,
    })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Cannot reach the server. Is the API running?')
  }

  if (response.status === 204) return undefined as T

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const error = data?.error
    // an expired or bad token: forget it so the app sends the user to login
    if (response.status === 401 && token) logout()
    throw new ApiError(
      response.status,
      error?.code ?? 'UNKNOWN_ERROR',
      error?.message ?? 'Something went wrong',
      error?.details,
    )
  }
  return data as T
}
