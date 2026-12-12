import { BrowserRouter, Navigate, Route, Routes } from 'react-router'

import { AuthProvider } from './auth/AuthContext'
import { RequireAdmin, RequireAuth } from './auth/guards'
import Layout from './components/Layout'
import { ToastProvider } from './components/Toast'
import AdminPage from './pages/AdminPage'
import AuthPage from './pages/AuthPage'
import EventsPage from './pages/EventsPage'
import MyBookingsPage from './pages/MyBookingsPage'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <Routes>
            <Route path="/login" element={<AuthPage mode="login" />} />
            <Route path="/register" element={<AuthPage mode="register" />} />
            {/* Every event endpoint requires a token, so the whole app sits behind sign-in. */}
            <Route element={<RequireAuth />}>
              <Route element={<Layout />}>
                <Route index element={<EventsPage />} />
                <Route path="/bookings" element={<MyBookingsPage />} />
                <Route element={<RequireAdmin />}>
                  <Route path="/admin" element={<AdminPage />} />
                </Route>
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}
