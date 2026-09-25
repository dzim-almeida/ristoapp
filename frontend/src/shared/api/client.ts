import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'

import { readErrorCode } from './errors'
import { getSessionHandlers } from './session'

declare module 'axios' {
  interface AxiosRequestConfig {
    /** Do not try a refresh if this request gets a 401 (auth routes). */
    skipAuthRefresh?: boolean
    /** Internal flag: request already repeated after a refresh. */
    _retried?: boolean
  }
}

export const http = axios.create({
  baseURL: `${import.meta.env.VITE_API_BASE_URL ?? ''}/api/v1`,
  // Sends the HttpOnly refresh cookie cross-origin
  withCredentials: true,
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
})

// --- Request: attach the access token ------------------------------------------------

http.interceptors.request.use((config) => {
  const token = getSessionHandlers().getAccessToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// --- Response: transparent refresh ----------------------------------------------------

// One shared promise instead of an isRefreshing flag plus a queue: every 401 of
// the same expiration awaits the same refresh, and `finally` frees it for the
// next cycle.
let refreshInFlight: Promise<string> | null = null

function refreshOnce(): Promise<string> {
  refreshInFlight ??= getSessionHandlers()
    .refreshSession()
    .finally(() => {
      refreshInFlight = null
    })
  return refreshInFlight
}

function isExpiredAccessToken(error: AxiosError): boolean {
  // Only this code means "renew": 401 INVALID_CREDENTIALS is a wrong password,
  // and a body outside the contract is not trusted.
  return (
    error.response?.status === 401 &&
    readErrorCode(error.response.data) === 'ACCESS_TOKEN_INVALID'
  )
}

http.interceptors.response.use(undefined, async (error: AxiosError) => {
  const original = error.config as InternalAxiosRequestConfig | undefined

  if (!original || original.skipAuthRefresh || original._retried || !isExpiredAccessToken(error)) {
    throw error
  }

  try {
    const token = await refreshOnce()
    original._retried = true
    original.headers.Authorization = `Bearer ${token}`
    return http(original)
  } catch {
    getSessionHandlers().onSessionExpired()
    throw error
  }
})
