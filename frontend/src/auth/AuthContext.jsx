import { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react'

import { createApiClient } from '../lib/api'
import { clearSession, loadSession, saveSession } from './session'

export const AuthContext = createContext(null)

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export function AuthProvider({ children }) {
  const [session, setSession] = useState(loadSession)
  // The API client outlives renders, so it reads the token through a ref
  // instead of capturing a stale value.
  const tokenRef = useRef(session?.token ?? null)

  const endSession = useCallback(() => {
    tokenRef.current = null
    clearSession()
    setSession(null)
  }, [])

  const api = useMemo(
    () =>
      createApiClient({
        baseURL: API_URL,
        getToken: () => tokenRef.current,
        // An expired token signs the user out; the route guards then send
        // them to /login without every page handling 401 itself.
        onUnauthorized: endSession,
      }),
    [endSession],
  )

  const login = useCallback(
    async (email, password) => {
      const { access_token: token, user } = await api.post('/api/auth/login', { email, password })
      tokenRef.current = token
      saveSession({ token, user })
      setSession({ token, user })
      return user
    },
    [api],
  )

  const register = useCallback(
    async (name, email, password) => {
      await api.post('/api/auth/register', { name, email, password })
      return login(email, password)
    },
    [api, login],
  )

  const value = useMemo(
    () => ({ user: session?.user ?? null, api, login, register, logout: endSession }),
    [session, api, login, register, endSession],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>')
  return context
}
