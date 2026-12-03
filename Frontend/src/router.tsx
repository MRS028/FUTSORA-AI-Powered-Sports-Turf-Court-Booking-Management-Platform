import { createBrowserRouter } from 'react-router'
import { AppLayout } from '@/components/layout/AppLayout'
import { LandingPage } from '@/pages/Landing'
import { VenuesPage } from '@/pages/Venues'
import { VenueDetailPage } from '@/pages/VenueDetail'
import { CourtsPage } from '@/pages/Courts'
import { CourtDetailPage } from '@/pages/CourtDetail'
import { LoginPage, RegisterPage } from '@/pages/Auth'
import { NotFoundPage } from '@/pages/NotFound'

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
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
