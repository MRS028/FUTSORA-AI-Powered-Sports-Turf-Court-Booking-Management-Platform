import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import type {
  Booking,
  Invoice,
  MyRefund,
  MyRefundSummary,
  ContactMessage,
  AppNotification,
  BookingStatus,
  DailyReport,
  Refund,
  ChatReply,
  Checkout,
  Court,
  Membership,
  Overview,
  RevenueReport,
  BookingReport,
  CourtSummary,
  PaymentStatistics,
  RecentActivities,
  Page,
  Payment,
  PriceRule,
  Quote,
  Slot,
  User,
  Venue,
  VenuePolicy,
} from './types'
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

export function useVerifyEmail() {
  return useMutation({
    mutationFn: (token: string) =>
      api<Schemas['MessageResponse']>('/auth/verify-email', { method: 'POST', body: { token } }),
  })
}

export function useResendVerification() {
  return useMutation({
    mutationFn: (email: string) =>
      api<Schemas['MessageResponse']>('/auth/resend-verification', { method: 'POST', body: { email } }),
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

// ---- bookings and payments (need a login) ----

export function useQuote() {
  return useMutation({
    mutationFn: (data: Schemas['QuoteRequest']) =>
      api<Quote>('/bookings/quote', { method: 'POST', body: data }),
  })
}

export function useCreateBooking() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (data: Schemas['BookingCreate']) =>
      api<Booking>('/bookings', { method: 'POST', body: data }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['bookings'] })
      client.invalidateQueries({ queryKey: ['slots'] })
    },
  })
}

export function useBookings(params: { status?: string; page?: number; size?: number }) {
  return useQuery({
    queryKey: ['bookings', params],
    queryFn: () => api<Page<Booking>>('/bookings', { query: params }),
    placeholderData: keepPreviousData,
  })
}

export function useBooking(id: number) {
  return useQuery({ queryKey: ['booking', id], queryFn: () => api<Booking>(`/bookings/${id}`) })
}

export function useInvoice(id: number) {
  return useQuery({ queryKey: ['invoice', id], queryFn: () => api<Invoice>(`/bookings/${id}/invoice`) })
}

export function useCancelBooking() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => api<Booking>(`/bookings/${id}/cancel`, { method: 'POST' }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['bookings'] })
      client.invalidateQueries({ queryKey: ['booking'] })
      client.invalidateQueries({ queryKey: ['slots'] })
    },
  })
}

export function usePaymentRefunds(paymentId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['payment-refunds', paymentId],
    enabled,
    queryFn: () => api<Page<Refund>>(`/payments/${paymentId}/refunds`),
  })
}

export function useBookingPayments(bookingId: number) {
  return useQuery({
    queryKey: ['booking-payments', bookingId],
    queryFn: () => api<Page<Payment>>(`/bookings/${bookingId}/payments`),
  })
}

export function useInitPayment() {
  return useMutation({
    mutationFn: (data: Schemas['InitializePaymentRequest']) =>
      api<Checkout>('/payments/initialize', { method: 'POST', body: data }),
  })
}

export function usePayment(id: number, options?: { poll?: boolean }) {
  return useQuery({
    queryKey: ['payment', id],
    queryFn: () => api<Payment>(`/payments/${id}`),
    enabled: id > 0,
    refetchInterval: options?.poll ? 3000 : false,
  })
}

export function useSyncPayment() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => api<Payment>(`/payments/${id}/sync`, { method: 'POST' }),
    onSuccess: (payment) => {
      client.setQueryData(['payment', payment.id], payment)
      client.invalidateQueries({ queryKey: ['booking'] })
      client.invalidateQueries({ queryKey: ['bookings'] })
    },
  })
}

export function usePaymentHistory(params: { page?: number; size?: number }) {
  return useQuery({
    queryKey: ['payment-history', params],
    queryFn: () => api<Page<Payment>>('/payments/history', { query: params }),
    placeholderData: keepPreviousData,
  })
}

export function useMyMemberships() {
  return useQuery({
    queryKey: ['my-memberships'],
    queryFn: () => api<Page<Membership>>('/memberships/me', { query: { size: 50 } }),
  })
}

// ---- AI assistant ----

export function useChat() {
  return useMutation({
    mutationFn: (data: Schemas['ChatRequest']) =>
      api<ChatReply>('/chat', { method: 'POST', body: data }),
  })
}

// ---- admin dashboard ----

export function useOverview() {
  return useQuery({
    queryKey: ['dash-overview'],
    queryFn: () => api<Overview>('/admin/dashboard/overview'),
    refetchInterval: 60_000,
  })
}

export interface DateRange {
  date_from: string
  date_to: string
}

export function useRevenue(range: DateRange) {
  return useQuery({
    queryKey: ['dash-revenue', range],
    queryFn: () => api<RevenueReport>('/admin/dashboard/revenue', { query: { ...range } }),
    placeholderData: keepPreviousData,
  })
}

export function useBookingReport(range: DateRange) {
  return useQuery({
    queryKey: ['dash-bookings', range],
    queryFn: () => api<BookingReport>('/admin/dashboard/bookings', { query: { ...range } }),
    placeholderData: keepPreviousData,
  })
}

export function useCourtSummary(range: DateRange) {
  return useQuery({
    queryKey: ['dash-courts', range],
    queryFn: () => api<CourtSummary[]>('/admin/dashboard/courts', { query: { ...range } }),
    placeholderData: keepPreviousData,
  })
}

export function usePaymentStatistics(range: DateRange) {
  return useQuery({
    queryKey: ['dash-payments', range],
    queryFn: () => api<PaymentStatistics>('/admin/dashboard/payment-statistics', { query: { ...range } }),
    placeholderData: keepPreviousData,
  })
}

export function useRecentActivities() {
  return useQuery({
    queryKey: ['dash-recent'],
    queryFn: () => api<RecentActivities>('/admin/dashboard/recent-activities', { query: { limit: 8 } }),
    refetchInterval: 60_000,
  })
}

// ---- staff and admin tools ----

export function useCustomers(search?: string) {
  return useQuery({
    queryKey: ['customers', search],
    queryFn: () => api<Page<Schemas['CustomerResponse']>>('/customers', { query: { search, size: 100 } }),
    staleTime: 5 * 60_000,
  })
}

// names for a list of user ids (staff only), so bookings show a name instead of "User #26"
export function useUserNames(ids: number[]) {
  const unique = [...new Set(ids)].sort((a, b) => a - b)
  return useQuery({
    queryKey: ['user-names', unique],
    enabled: unique.length > 0,
    queryFn: () => api<Page<Schemas['CustomerResponse']>>('/customers', { query: { ids: unique, size: 100 } }),
    select: (page) => new Map(page.items.map((c) => [c.id, c.name])),
  })
}

export function useChangeStatus() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ id, status }: { id: number; status: BookingStatus }) =>
      api<Booking>(`/bookings/${id}/status`, { method: 'PATCH', body: { status } }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['bookings'] })
      client.invalidateQueries({ queryKey: ['booking'] })
    },
  })
}

export function useOfflinePayment() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ bookingId, ...body }: { bookingId: number } & Schemas['OfflinePaymentRequest']) =>
      api<Payment>(`/bookings/${bookingId}/payments`, { method: 'POST', body }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['bookings'] })
      client.invalidateQueries({ queryKey: ['booking'] })
      client.invalidateQueries({ queryKey: ['booking-payments'] })
    },
  })
}

export function useDailyReport(date: string) {
  return useQuery({
    queryKey: ['daily-report', date],
    queryFn: () => api<DailyReport>('/reports/daily', { query: { date } }),
  })
}

export function useAdminPayments(params: { status?: string; gateway?: string; page?: number; size?: number }, attention = false) {
  return useQuery({
    queryKey: ['admin-payments', params, attention],
    queryFn: () =>
      api<Page<Payment>>(attention ? '/admin/payments/attention' : '/admin/payments', { query: params }),
    placeholderData: keepPreviousData,
  })
}

export function useReviewPayment() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ id, accept }: { id: number; accept: boolean }) =>
      api<Payment>(`/admin/payments/${id}/review`, { method: 'POST', body: { accept } }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['admin-payments'] }),
  })
}

export function useRefundQuote(paymentId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['refund-quote', paymentId],
    queryFn: () => api<Schemas['RefundQuote']>(`/payments/${paymentId}/refund-quote`),
    enabled,
    retry: false,
  })
}

export function useCreateRefund() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ paymentId, ...body }: { paymentId: number } & Schemas['RefundRequest']) =>
      api<Refund>(`/payments/${paymentId}/refund`, { method: 'POST', body }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['admin-payments'] })
      client.invalidateQueries({ queryKey: ['admin-refunds'] })
    },
  })
}

export function useAdminRefunds(params: { status?: string; page?: number; size?: number }) {
  return useQuery({
    queryKey: ['admin-refunds', params],
    queryFn: () => api<Page<Refund>>('/admin/refunds', { query: params }),
    placeholderData: keepPreviousData,
  })
}

export function useRefundActions() {
  const client = useQueryClient()
  const done = () => client.invalidateQueries({ queryKey: ['admin-refunds'] })
  return {
    sync: useMutation({
      mutationFn: (id: number) => api<Refund>(`/refunds/${id}/sync`, { method: 'POST' }),
      onSuccess: done,
    }),
    update: useMutation({
      mutationFn: ({ id, ...body }: { id: number } & Schemas['RefundUpdate']) =>
        api<Refund>(`/refunds/${id}`, { method: 'PATCH', body }),
      onSuccess: done,
    }),
  }
}

// ---------- admin: venues, courts, pricing ----------

export function useAdminVenues(page: number, search?: string) {
  return useQuery({
    queryKey: ['admin-venues', page, search],
    queryFn: () => api<Page<Venue>>('/admin/venues', { query: { page, size: 6, search } }),
    placeholderData: keepPreviousData,
  })
}

export function useAdminCourts(venueId: number) {
  return useQuery({
    queryKey: ['admin-courts', venueId],
    queryFn: () => api<Page<Court>>('/admin/courts', { query: { venue_id: venueId, size: 100 } }),
  })
}

// one hook that gives all create / update / delete actions, they all refresh the same lists
export function useCatalogActions() {
  const client = useQueryClient()
  const refresh = () => {
    for (const key of ['admin-venues', 'admin-courts', 'venues', 'courts', 'price-rules', 'venue-policy']) {
      client.invalidateQueries({ queryKey: [key] })
    }
  }
  const useAction = <T,>(fn: (input: T) => Promise<unknown>) => useMutation({ mutationFn: fn, onSuccess: refresh })
  return {
    createVenue: useAction((body: Schemas['VenueCreate']) => api('/venues', { method: 'POST', body })),
    updateVenue: useAction(({ id, ...body }: { id: number } & Schemas['VenueUpdate']) => api(`/venues/${id}`, { method: 'PATCH', body })),
    savePolicy: useAction(({ id, ...body }: { id: number } & Schemas['VenuePolicyRequest']) => api(`/venues/${id}/policy`, { method: 'PUT', body })),
    createCourt: useAction((body: Schemas['CourtCreate']) => api('/courts', { method: 'POST', body })),
    updateCourt: useAction(({ id, ...body }: { id: number } & Schemas['CourtUpdate']) => api(`/courts/${id}`, { method: 'PATCH', body })),
    createRule: useAction(({ courtId, ...body }: { courtId: number } & Schemas['PriceRuleCreate']) => api(`/courts/${courtId}/price-rules`, { method: 'POST', body })),
    deleteRule: useAction((id: number) => api(`/price-rules/${id}`, { method: 'DELETE' })),
  }
}

// ---------- admin: settings ----------

export function useAdminSettings() {
  return useQuery({ queryKey: ['admin-settings'], queryFn: () => api<Schemas['SettingResponse'][]>('/admin/settings') })
}

export function useSystemStatus() {
  return useQuery({ queryKey: ['system-status'], queryFn: () => api<Schemas['SystemStatus']>('/admin/settings/status') })
}

// values: key -> new value, null puts the default back
export function useSaveSettings() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (values: Record<string, string | number | boolean | null>) =>
      api<Schemas['SettingResponse'][]>('/admin/settings', { method: 'PATCH', body: { values } }),
    onSuccess: (items) => client.setQueryData(['admin-settings'], items),
  })
}

// ---------- admin: offers and price increases ----------

export function usePriceAdjustments(venueId: number | undefined) {
  return useQuery({
    queryKey: ['price-adjustments', venueId],
    enabled: venueId !== undefined,
    queryFn: () => api<Page<Schemas['AdjustmentResponse']>>('/price-adjustments', { query: { venue_id: venueId, size: 100 } }),
  })
}

export function usePriceAdjustmentActions() {
  const client = useQueryClient()
  // prices change, so cached slots and quotes are old now
  const refresh = () => {
    for (const key of ['price-adjustments', 'slots', 'quote']) client.invalidateQueries({ queryKey: [key] })
  }
  const useAction = <T,>(fn: (input: T) => Promise<unknown>) => useMutation({ mutationFn: fn, onSuccess: refresh })
  return {
    create: useAction((body: Schemas['AdjustmentCreate']) => api('/price-adjustments', { method: 'POST', body })),
    update: useAction(({ id, ...body }: { id: number } & Schemas['AdjustmentUpdate']) => api(`/price-adjustments/${id}`, { method: 'PATCH', body })),
    remove: useAction((id: number) => api(`/price-adjustments/${id}`, { method: 'DELETE' })),
  }
}

// ---------- admin: users and memberships ----------

export function useAdminUsers(params: { role?: string; search?: string; page: number }) {
  return useQuery({
    queryKey: ['admin-users', params],
    queryFn: () => api<Page<Schemas['UserResponse']>>('/admin/users', { query: { ...params, size: 10 } }),
    placeholderData: keepPreviousData,
  })
}

export function useUpdateUser() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ id, ...body }: { id: number } & Schemas['UserUpdateRequest']) =>
      api<Schemas['UserResponse']>(`/admin/users/${id}`, { method: 'PATCH', body }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['admin-users'] }),
  })
}

export function useAdminMemberships(page: number) {
  return useQuery({
    queryKey: ['admin-memberships', page],
    queryFn: () => api<Page<Schemas['MembershipResponse']>>('/memberships', { query: { page, size: 10 } }),
    placeholderData: keepPreviousData,
  })
}

export function useMembershipActions() {
  const client = useQueryClient()
  const refresh = () => client.invalidateQueries({ queryKey: ['admin-memberships'] })
  return {
    create: useMutation({
      mutationFn: (body: Schemas['MembershipCreate']) => api('/memberships', { method: 'POST', body }),
      onSuccess: refresh,
    }),
    remove: useMutation({
      mutationFn: (id: number) => api(`/memberships/${id}`, { method: 'DELETE' }),
      onSuccess: refresh,
    }),
  }
}

export function useUploadImage() {
  return useMutation({
    mutationFn: (file: File) => {
      const body = new FormData()
      body.append('file', file)
      return api<{ url: string }>('/uploads/images', { method: 'POST', body })
    },
  })
}

// ---- my profile ----

export function useUpdateProfile() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (body: Schemas['ProfileUpdate']) => api<User>('/auth/me', { method: 'PATCH', body }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['me'] }),
  })
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (body: Schemas['ChangePasswordRequest']) =>
      api<Schemas['MessageResponse']>('/auth/change-password', { method: 'POST', body }),
  })
}

export function useUploadAvatar() {
  return useMutation({
    mutationFn: (file: File) => {
      const body = new FormData()
      body.append('file', file)
      return api<{ url: string }>('/uploads/avatar', { method: 'POST', body })
    },
  })
}

// ---- notifications (the bell checks every 30 seconds while the user is signed in) ----

export function useUnreadCount() {
  const token = useAuth((state) => state.token)
  return useQuery({
    queryKey: ['notifications', 'unread'],
    queryFn: () => api<{ unread: number }>('/notifications/unread-count'),
    enabled: !!token,
    refetchInterval: 30_000,
  })
}

export function useNotifications(params: { unread_only?: boolean; page?: number; size?: number }, enabled = true) {
  return useQuery({
    queryKey: ['notifications', 'list', params],
    queryFn: () => api<Page<AppNotification>>('/notifications', { query: params }),
    enabled,
    placeholderData: keepPreviousData,
  })
}

export function useReadNotification() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => api<AppNotification>(`/notifications/${id}/read`, { method: 'POST' }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['notifications'] }),
  })
}

export function useReadAllNotifications() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: () => api<void>('/notifications/read-all', { method: 'POST' }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['notifications'] }),
  })
}

// ---- contact form and the admin inbox ----

export function useSendContact() {
  return useMutation({
    mutationFn: (data: { name: string; email: string; subject: string; message: string }) =>
      api<{ message: string }>('/contact', { method: 'POST', body: data }),
  })
}

export function useAdminMessages(params: { status?: string; page?: number; size?: number }) {
  return useQuery({
    queryKey: ['admin-messages', params],
    queryFn: () => api<Page<ContactMessage>>('/admin/messages', { query: params }),
    placeholderData: keepPreviousData,
  })
}

export function useSetMessageStatus() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ id, status }: { id: number; status: 'new' | 'handled' }) =>
      api<ContactMessage>(`/admin/messages/${id}`, { method: 'PATCH', body: { status } }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['admin-messages'] }),
  })
}

// ---- the signed in user's own refunds ----

export function useMyRefunds(params: { status?: string; page?: number; size?: number }) {
  return useQuery({
    queryKey: ['my-refunds', params],
    queryFn: () => api<Page<MyRefund>>('/my-refunds', { query: params }),
    placeholderData: keepPreviousData,
  })
}

export function useMyRefundSummary() {
  return useQuery({ queryKey: ['my-refunds', 'summary'], queryFn: () => api<MyRefundSummary>('/my-refunds/summary') })
}
