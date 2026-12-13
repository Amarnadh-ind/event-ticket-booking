import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { vi } from 'vitest'

import { AuthContext } from '../auth/AuthContext'
import { ToastProvider } from '../components/Toast'

/**
 * Renders a page with a fake API: each test maps "METHOD /path" to a result
 * (or a function of the request), and every call is recorded.
 */
export function fakeApi(routes) {
  const calls = []
  const handle = (method) =>
    vi.fn(async (url, bodyOrConfig) => {
      calls.push({ method, url, body: bodyOrConfig })
      const key = `${method} ${url}`
      if (!(key in routes)) throw new Error(`Unexpected request: ${key}`)
      const result = typeof routes[key] === 'function' ? routes[key](bodyOrConfig) : routes[key]
      if (result instanceof Error) throw result
      return structuredClone(result)
    })
  return { get: handle('GET'), post: handle('POST'), put: handle('PUT'), delete: handle('DELETE'), calls }
}

export function renderWithApp(ui, { api, user = { id: 1, name: 'Asha', role: 'user' }, path = '/' } = {}) {
  return render(
    <AuthContext.Provider value={{ user, api, logout: vi.fn() }}>
      <ToastProvider>
        <MemoryRouter initialEntries={[path]}>{ui}</MemoryRouter>
      </ToastProvider>
    </AuthContext.Provider>,
  )
}

export function futureIso(days) {
  return new Date(Date.now() + days * 86_400_000).toISOString()
}
