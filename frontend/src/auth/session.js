const STORAGE_KEY = 'stagedoor.session'

/** The persisted { token, user } pair, or null if absent or unreadable. */
export function loadSession() {
  try {
    const session = JSON.parse(localStorage.getItem(STORAGE_KEY))
    return session && typeof session.token === 'string' && session.user ? session : null
  } catch {
    // Corrupted storage must never brick the app; just start signed out.
    return null
  }
}

export function saveSession(session) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(session))
}

export function clearSession() {
  localStorage.removeItem(STORAGE_KEY)
}
