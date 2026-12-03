import { createBrowserRouter } from 'react-router'
import { AppLayout } from '@/components/layout/AppLayout'
import { LandingPage } from '@/pages/Landing'
import { NotFoundPage } from '@/pages/NotFound'
import { RequireAuth } from '@/components/layout/RequireAuth'
import { AdminLayout } from '@/components/admin/AdminLayout'

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { path: '/', element: <LandingPage /> },
      { path: '/venues', lazy: async () => ({ Component: (await import('@/pages/Venues')).VenuesPage }) },
      { path: '/venues/:id', lazy: async () => ({ Component: (await import('@/pages/VenueDetail')).VenueDetailPage }) },
      { path: '/courts', lazy: async () => ({ Component: (await import('@/pages/Courts')).CourtsPage }) },
      { path: '/courts/:id', lazy: async () => ({ Component: (await import('@/pages/CourtDetail')).CourtDetailPage }) },
      { path: '/login', lazy: async () => ({ Component: (await import('@/pages/Auth')).LoginPage }) },
      { path: '/register', lazy: async () => ({ Component: (await import('@/pages/Auth')).RegisterPage }) },
      { path: '/verify-email', lazy: async () => ({ Component: (await import('@/pages/VerifyEmail')).VerifyEmailPage }) },
      {
        element: <RequireAuth />,
        children: [
          { path: '/bookings', lazy: async () => ({ Component: (await import('@/pages/MyBookings')).MyBookingsPage }) },
          { path: '/bookings/:id', lazy: async () => ({ Component: (await import('@/pages/BookingDetail')).BookingDetailPage }) },
          { path: '/payment/result', lazy: async () => ({ Component: (await import('@/pages/PaymentResult')).PaymentResultPage }) },
          { path: '/profile', lazy: async () => ({ Component: (await import('@/pages/Profile')).ProfilePage }) },
        ],
      },
      {
        element: <RequireAuth roles={['admin', 'staff']} />,
        children: [
          {
            path: '/admin',
            element: <AdminLayout />,
            children: [
              { index: true, lazy: async () => ({ Component: (await import('@/pages/admin/Overview')).OverviewPage }) },
              { path: 'bookings', lazy: async () => ({ Component: (await import('@/pages/admin/Bookings')).AdminBookingsPage }) },
              { path: 'daily', lazy: async () => ({ Component: (await import('@/pages/admin/DailyReport')).DailyReportPage }) },
              { path: 'payments', lazy: async () => ({ Component: (await import('@/pages/admin/Payments')).AdminPaymentsPage }) },
              { path: 'refunds', lazy: async () => ({ Component: (await import('@/pages/admin/Refunds')).AdminRefundsPage }) },
              { path: 'offers', lazy: async () => ({ Component: (await import('@/pages/admin/Offers')).AdminOffersPage }) },
              { path: 'settings', lazy: async () => ({ Component: (await import('@/pages/admin/Settings')).AdminSettingsPage }) },
              { path: 'venues', lazy: async () => ({ Component: (await import('@/pages/admin/Venues')).AdminVenuesPage }) },
              { path: 'users', lazy: async () => ({ Component: (await import('@/pages/admin/Users')).AdminUsersPage }) },
            ],
          },
        ],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
