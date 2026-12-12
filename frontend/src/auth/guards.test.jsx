import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { describe, expect, it } from 'vitest'

import { AuthContext } from './AuthContext'
import { RequireAdmin, RequireAuth } from './guards'

function renderAt(path, user) {
  render(
    <AuthContext.Provider value={{ user }}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/login" element={<p>Login page</p>} />
          <Route path="/" element={<p>Home page</p>} />
          <Route element={<RequireAuth />}>
            <Route path="/bookings" element={<p>My bookings page</p>} />
          </Route>
          <Route element={<RequireAdmin />}>
            <Route path="/admin" element={<p>Admin page</p>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>,
  )
}

const USER = { id: 1, role: 'user' }
const ADMIN = { id: 2, role: 'admin' }

describe('route guards', () => {
  it('sends signed-out visitors to the login page', () => {
    renderAt('/bookings', null)

    expect(screen.getByText('Login page')).toBeInTheDocument()
  })

  it('lets signed-in users through', () => {
    renderAt('/bookings', USER)

    expect(screen.getByText('My bookings page')).toBeInTheDocument()
  })

  it('sends regular users away from admin screens', () => {
    renderAt('/admin', USER)

    expect(screen.getByText('Home page')).toBeInTheDocument()
  })

  it('sends signed-out visitors from admin screens to login', () => {
    renderAt('/admin', null)

    expect(screen.getByText('Login page')).toBeInTheDocument()
  })

  it('lets admins into admin screens', () => {
    renderAt('/admin', ADMIN)

    expect(screen.getByText('Admin page')).toBeInTheDocument()
  })
})
