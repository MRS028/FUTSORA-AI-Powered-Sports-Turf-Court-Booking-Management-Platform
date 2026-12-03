import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError } from './client'
import { useAuth } from '@/stores/auth'

const fetchMock = vi.fn()

function reply(status: number, body: unknown) {
  fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(body), { status }))
}

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
  useAuth.setState({ token: null })
})
afterEach(() => {
  fetchMock.mockReset()
  vi.unstubAllGlobals()
})

describe('api client', () => {
  it('sends the token and JSON body', async () => {
    useAuth.setState({ token: 'abc' })
    reply(200, { ok: true })

    await api('/things', { method: 'POST', body: { a: 1 } })

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/v1/things')
    expect(init.headers.Authorization).toBe('Bearer abc')
    expect(init.headers['Content-Type']).toBe('application/json')
    expect(init.body).toBe('{"a":1}')
  })

  it('sends a file as it is, without a JSON header', async () => {
    reply(201, { url: 'x' })
    const form = new FormData()
    form.append('file', new Blob(['x']), 'a.png')

    await api('/uploads/images', { method: 'POST', body: form })

    const init = fetchMock.mock.calls[0][1]
    expect(init.body).toBe(form)
    expect(init.headers['Content-Type']).toBeUndefined()
  })

  it('turns the server error format into an ApiError', async () => {
    reply(403, { error: { code: 'EMAIL_NOT_VERIFIED', message: 'Please confirm your email first.' } })

    const error = (await api('/auth/login', { method: 'POST', body: {} }).catch((e: unknown) => e)) as ApiError

    expect(error).toBeInstanceOf(ApiError)
    expect(error.code).toBe('EMAIL_NOT_VERIFIED')
    expect(error.status).toBe(403)
  })

  it('forgets a rejected token', async () => {
    useAuth.setState({ token: 'old' })
    reply(401, { error: { code: 'UNAUTHORIZED', message: 'expired' } })

    await api('/auth/me').catch(() => undefined)

    expect(useAuth.getState().token).toBeNull()
  })

  it('reports an unreachable server clearly', async () => {
    fetchMock.mockRejectedValueOnce(new TypeError('failed'))

    const error = (await api('/health').catch((e: unknown) => e)) as ApiError

    expect(error.code).toBe('NETWORK_ERROR')
  })
})
