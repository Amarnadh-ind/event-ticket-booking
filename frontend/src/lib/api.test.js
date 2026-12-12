import { describe, expect, it, vi } from 'vitest'

import { ApiError, createApiClient } from './api'

/**
 * A fake axios adapter: lets each test decide what the "server" answers
 * without a network or a mocking library.
 */
function fakeAdapter(respond) {
  const calls = []
  const adapter = async (config) => {
    calls.push(config)
    const { status = 200, data = null, networkError = false } = respond(config)
    if (networkError) {
      const error = new Error('Network Error')
      error.isAxiosError = true
      error.config = config
      throw error
    }
    const response = { status, data, headers: {}, config, statusText: '' }
    if (status >= 400) {
      const error = new Error(`Request failed with status code ${status}`)
      error.isAxiosError = true
      error.config = config
      error.response = response
      throw error
    }
    return response
  }
  return { adapter, calls }
}

function client(respond, options = {}) {
  const fake = fakeAdapter(respond)
  const api = createApiClient({
    baseURL: 'http://api.test',
    getToken: () => null,
    onUnauthorized: () => {},
    adapter: fake.adapter,
    ...options,
  })
  return { api, calls: fake.calls }
}

describe('createApiClient', () => {
  it('resolves with the response body on success', async () => {
    const { api } = client(() => ({ data: [{ id: 1 }] }))

    await expect(api.get('/api/events')).resolves.toEqual([{ id: 1 }])
  })

  it('sends the bearer token when one is stored', async () => {
    const { api, calls } = client(() => ({ data: {} }), { getToken: () => 'abc.def.ghi' })

    await api.get('/api/bookings/me')

    expect(calls[0].headers.Authorization).toBe('Bearer abc.def.ghi')
  })

  it('sends no Authorization header when signed out', async () => {
    const { api, calls } = client(() => ({ data: {} }))

    await api.get('/api/events')

    expect(calls[0].headers.Authorization).toBeUndefined()
  })

  it("rejects with the server's own error message and status", async () => {
    const { api } = client(() => ({ status: 409, data: { error: "Event code 'ROCK' already exists" } }))

    const error = await api.post('/api/events', {}).catch((e) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error.message).toBe("Event code 'ROCK' already exists")
    expect(error.status).toBe(409)
  })

  it('explains a network failure in plain words with status 0', async () => {
    const { api } = client(() => ({ networkError: true }))

    const error = await api.get('/api/events').catch((e) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(0)
    expect(error.message).toBe("Can't reach the server. Check your connection and try again.")
  })

  it('falls back to a friendly message when a server error has no body', async () => {
    const { api } = client(() => ({ status: 500, data: '<html>oops</html>' }))

    const error = await api.get('/api/events').catch((e) => e)

    expect(error.status).toBe(500)
    expect(error.message).toBe('Something went wrong on our side. Please try again.')
  })

  it('tells the app the session is over when an authenticated call gets 401', async () => {
    const onUnauthorized = vi.fn()
    const { api } = client(() => ({ status: 401, data: { error: 'Invalid or expired token' } }), {
      getToken: () => 'expired',
      onUnauthorized,
    })

    await api.get('/api/bookings/me').catch(() => {})

    expect(onUnauthorized).toHaveBeenCalledOnce()
  })

  it('does not treat a failed login as an expired session', async () => {
    // Wrong password is a form error, not a reason to bounce the user around.
    const onUnauthorized = vi.fn()
    const { api } = client(() => ({ status: 401, data: { error: 'Invalid email or password' } }), {
      onUnauthorized,
    })

    const error = await api.post('/api/auth/login', {}).catch((e) => e)

    expect(onUnauthorized).not.toHaveBeenCalled()
    expect(error.message).toBe('Invalid email or password')
  })
})
