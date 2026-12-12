import { describe, expect, it } from 'vitest'

import { clearSession, loadSession, saveSession } from './session'

const SESSION = { token: 'a.b.c', user: { id: 1, name: 'Asha', email: 'asha@example.com', role: 'user' } }

describe('session storage', () => {
  it('returns null when nobody has signed in', () => {
    expect(loadSession()).toBeNull()
  })

  it('round-trips a saved session', () => {
    saveSession(SESSION)

    expect(loadSession()).toEqual(SESSION)
  })

  it('forgets the session on clear', () => {
    saveSession(SESSION)
    clearSession()

    expect(loadSession()).toBeNull()
  })

  it('treats corrupted storage as signed out instead of crashing', () => {
    localStorage.setItem('stagedoor.session', '{not json')

    expect(loadSession()).toBeNull()
  })

  it('treats a stored session without a token as signed out', () => {
    localStorage.setItem('stagedoor.session', JSON.stringify({ user: SESSION.user }))

    expect(loadSession()).toBeNull()
  })
})
