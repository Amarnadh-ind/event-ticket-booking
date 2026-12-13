import { afterEach, describe, expect, it, vi } from 'vitest'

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

  describe('when the browser refuses storage (private mode, quota, blocked)', () => {
    afterEach(() => vi.restoreAllMocks())

    it('still lets sign-in complete when saving fails', () => {
      vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
        throw new DOMException('full', 'QuotaExceededError')
      })

      expect(() => saveSession(SESSION)).not.toThrow()
    })

    it('still lets sign-out complete when clearing fails', () => {
      vi.spyOn(Storage.prototype, 'removeItem').mockImplementation(() => {
        throw new DOMException('blocked', 'SecurityError')
      })

      expect(() => clearSession()).not.toThrow()
    })

    it('starts signed out when reading is blocked', () => {
      vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
        throw new DOMException('blocked', 'SecurityError')
      })

      expect(loadSession()).toBeNull()
    })
  })
})
