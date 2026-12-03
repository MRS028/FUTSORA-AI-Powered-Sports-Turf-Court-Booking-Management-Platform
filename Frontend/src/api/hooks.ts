import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import type { Court, Page, PriceRule, Slot, User, Venue, VenuePolicy } from './types'
import type { components } from './schema'
import { useAuth } from '@/stores/auth'

type Schemas = components['schemas']

// ---- auth ----

export function useMe() {
  const token = useAuth((state) => state.token)
  return useQuery({
    queryKey: ['me', token],
    queryFn: () => api<User>('/auth/me'),
    enabled: !!token,
    staleTime: 60_000,
    retry: false,
  })
}

export function useLogin() {
  const setToken = useAuth((state) => state.setToken)
  const client = useQueryClient()
  return useMutation({
    mutationFn: (data: Schemas['LoginRequest']) =>
      api<Schemas['TokenResponse']>('/auth/login', { method: 'POST', body: data }),
    onSuccess: (response) => {
      setToken(response.access_token)
      client.clear()
    },
  })
}

export function useRegister() {
  return useMutation({
    mutationFn: (data: Schemas['RegisterRequest']) =>
      api<User>('/auth/register', { method: 'POST', body: data }),
  })
}

// ---- venues and courts (public) ----

export function useVenues(params: { search?: string; area?: string; page?: number; size?: number }) {
  return useQuery({
    queryKey: ['venues', params],
    queryFn: () => api<Page<Venue>>('/venues', { query: params }),
    placeholderData: keepPreviousData,
  })
}

export function useVenue(id: number) {
  return useQuery({ queryKey: ['venue', id], queryFn: () => api<Venue>(`/venues/${id}`) })
}

export function useVenuePolicy(id: number) {
  return useQuery({
    queryKey: ['venue-policy', id],
    queryFn: () => api<VenuePolicy>(`/venues/${id}/policy`),
    retry: false,
  })
}

export interface CourtFilters {
  venue_id?: number
  sport_type?: string
  min_price?: number
  max_price?: number
  search?: string
  page?: number
  size?: number
}

export function useCourts(filters: CourtFilters) {
  return useQuery({
    queryKey: ['courts', filters],
    queryFn: () => api<Page<Court>>('/courts', { query: { ...filters } }),
    placeholderData: keepPreviousData,
  })
}

export function useCourt(id: number) {
  return useQuery({ queryKey: ['court', id], queryFn: () => api<Court>(`/courts/${id}`) })
}

export function usePriceRules(courtId: number) {
  return useQuery({
    queryKey: ['price-rules', courtId],
    queryFn: () => api<PriceRule[]>(`/courts/${courtId}/price-rules`),
  })
}

export function useSlots(courtId: number, date: string) {
  return useQuery({
    queryKey: ['slots', courtId, date],
    queryFn: () => api<Slot[]>(`/courts/${courtId}/slots`, { query: { date } }),
    // free slots change quickly, so look again every half minute
    refetchInterval: 30_000,
  })
}
