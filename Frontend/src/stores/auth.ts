import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface AuthState {
  token: string | null
  setToken: (token: string) => void
  logout: () => void
}

// Only the token is kept (in localStorage). The user and role are always asked from the
// server (/auth/me), because the role must never be trusted from the browser.
export const useAuth = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      setToken: (token) => set({ token }),
      logout: () => set({ token: null }),
    }),
    { name: 'futsora-auth' },
  ),
)
