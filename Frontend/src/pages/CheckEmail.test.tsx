import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { describe, expect, it } from 'vitest'
import { CheckEmailPage } from './CheckEmail'

function open(state?: { email: string }) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[{ pathname: '/check-email', state }]}>
        <Routes>
          <Route path="/check-email" element={<CheckEmailPage />} />
          <Route path="/register" element={<p>register page</p>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('CheckEmailPage', () => {
  it('tells the new user where the link was sent', () => {
    open({ email: 'new@example.com' })
    expect(screen.getByText(/new@example.com/)).toBeInTheDocument()
  })

  it('sends someone who opens it directly back to sign up', () => {
    open()
    expect(screen.getByText('register page')).toBeInTheDocument()
  })
})
