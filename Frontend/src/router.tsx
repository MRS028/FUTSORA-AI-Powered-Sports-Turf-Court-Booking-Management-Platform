import { createBrowserRouter } from 'react-router'
import { AppLayout } from '@/components/layout/AppLayout'
import { LandingPage } from '@/pages/Landing'
import { VenuesPage } from '@/pages/Venues'
import { VenueDetailPage } from '@/pages/VenueDetail'
import { CourtsPage } from '@/pages/Courts'
import { CourtDetailPage } from '@/pages/CourtDetail'
import { LoginPage, RegisterPage } from '@/pages/Auth'
import { NotFoundPage } from '@/pages/NotFound'
import { RequireAuth } from '@/components/layout/RequireAuth'
import { MyBookingsPage } from '@/pages/MyBookings'
import { BookingDetailPage } from '@/pages/BookingDetail'
import { PaymentResultPage } from '@/pages/PaymentResult'
import { ProfilePage } from '@/pages/Profile'
import { AdminLayout } from '@/components/admin/AdminLayout'
import { VerifyEmailPage } from '@/pages/VerifyEmail'
import { OverviewPage } from '@/pages/admin/Overview'
import { AdminBookingsPage } from '@/pages/admin/Bookings'
import { DailyReportPage } from '@/pages/admin/DailyReport'
import { AdminPaymentsPage } from '@/pages/admin/Payments'
import { AdminRefundsPage } from '@/pages/admin/Refunds'
import { AdminVenuesPage } from '@/pages/admin/Venues'
import { AdminUsersPage } from '@/pages/admin/Users'

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { path: '/', element: <LandingPage /> },
      { path: '/venues', element: <VenuesPage /> },
      { path: '/venues/:id', element: <VenueDetailPage /> },
      { path: '/courts', element: <CourtsPage /> },
      { path: '/courts/:id', element: <CourtDetailPage /> },
      { path: '/login', element: <LoginPage /> },
      { path: '/register', element: <RegisterPage /> },
      { path: '/verify-email', element: <VerifyEmailPage /> },
      {
        element: <RequireAuth />,
        children: [
          { path: '/bookings', element: <MyBookingsPage /> },
          { path: '/bookings/:id', element: <BookingDetailPage /> },
          { path: '/payment/result', element: <PaymentResultPage /> },
          { path: '/profile', element: <ProfilePage /> },
        ],
      },
      {
        element: <RequireAuth roles={['admin', 'staff']} />,
        children: [
          {
            path: '/admin',
            element: <AdminLayout />,
            children: [
              { index: true, element: <OverviewPage /> },
              { path: 'bookings', element: <AdminBookingsPage /> },
              { path: 'daily', element: <DailyReportPage /> },
              { path: 'payments', element: <AdminPaymentsPage /> },
              { path: 'refunds', element: <AdminRefundsPage /> },
              { path: 'venues', element: <AdminVenuesPage /> },
              { path: 'users', element: <AdminUsersPage /> },
            ],
          },
        ],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
