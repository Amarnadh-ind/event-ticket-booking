import axios from 'axios'

const NETWORK_ERROR_MESSAGE = "Can't reach the server. Check your connection and try again."
const SERVER_ERROR_MESSAGE = 'Something went wrong on our side. Please try again.'
const FALLBACK_MESSAGE = 'The request could not be completed.'

// A 401 from these endpoints means "wrong credentials", not "session expired".
const CREDENTIAL_ENDPOINTS = ['/api/auth/login', '/api/auth/register']

/** The one error type the UI ever sees: a human sentence plus the HTTP status. */
export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function toApiError(error) {
  const response = error.response
  if (!response) return new ApiError(NETWORK_ERROR_MESSAGE, 0)

  const serverMessage = response.data && typeof response.data.error === 'string' ? response.data.error : null
  if (serverMessage) return new ApiError(serverMessage, response.status)
  return new ApiError(response.status >= 500 ? SERVER_ERROR_MESSAGE : FALLBACK_MESSAGE, response.status)
}

/**
 * Builds the HTTP client. Dependencies are injected (token source, session
 * expiry callback, adapter) so the client has no hidden coupling to storage
 * or routing and can be tested without a network.
 */
export function createApiClient({ baseURL, getToken, onUnauthorized, adapter }) {
  const http = axios.create({ baseURL, adapter, headers: { 'Content-Type': 'application/json' } })

  http.interceptors.request.use((config) => {
    const token = getToken()
    if (token) config.headers.Authorization = `Bearer ${token}`
    return config
  })

  http.interceptors.response.use(
    (response) => response.data,
    (error) => {
      const apiError = toApiError(error)
      const url = error.config?.url ?? ''
      if (apiError.status === 401 && !CREDENTIAL_ENDPOINTS.some((path) => url.endsWith(path))) {
        onUnauthorized()
      }
      return Promise.reject(apiError)
    },
  )

  return http
}
