import { Navigate, Outlet, useLocation } from 'react-router'

import { useAuth } from './AuthContext'

export function RequireAuth() {
  const { user } = useAuth()
  const location = useLocation()
  // Remember where they were headed so login can send them back there.
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Outlet />
}

export function RequireAdmin() {
  const { user } = useAuth()
  const location = useLocation()
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  if (user.role !== 'admin') return <Navigate to="/" replace />
  return <Outlet />
}
