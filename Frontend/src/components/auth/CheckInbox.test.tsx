import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { CheckInbox } from './CheckInbox'

function setup() {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ message: 'ok' }), { status: 202 }))
  vi.stubGlobal('fetch', fetchMock)
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter><CheckInbox email="a@b.com" title="Check your inbox" /></MemoryRouter>
    </QueryClientProvider>,
  )
  return fetchMock
}

describe('CheckInbox', () => {
  it('names the address the link was sent to', () => {
    setup()
    expect(screen.getByText(/a@b\.com/)).toBeInTheDocument()
  })

  it('asks the server to send the email again', async () => {
    const fetchMock = setup()

    await userEvent.click(screen.getByRole('button', { name: /send the email again/i }))

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/v1/auth/resend-verification')
    expect(JSON.parse(init.body)).toEqual({ email: 'a@b.com' })
  })
})
