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

// Persisting is best-effort: if the browser refuses storage (private mode,
// quota, blocked), the in-memory session still changes, it just won't
// survive a reload.
export function saveSession(session) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(session))
  } catch {
    /* keep the in-memory session */
  }
}

export function clearSession() {
  try {
    localStorage.removeItem(STORAGE_KEY)
  } catch {
    /* the in-memory session is cleared regardless */
  }
}
