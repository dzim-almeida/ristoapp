import { defineStore } from 'pinia'
import { computed, ref, shallowRef } from 'vue'
import { z } from 'zod'

import { toApiError } from '@/shared/api/errors'
import { queryClient } from '@/shared/api/query-client'

import { CHALLENGE_SAFETY_MARGIN_MS } from './constants'
import { authService } from './service'
import type { AuthCompany, AuthResponse, AuthUser, ChangePasswordStep, Role, SessionStatus } from './types'

/** Password step of a temporary password (Spec 15 §6). Memory only, like the access token. */
export interface PasswordChallenge {
  token: string
  /** E-mail typed on the login: shown on the screen and used by the password manager. */
  email: string
  /** Date.now() at which the backend stops accepting the token. */
  expiresAt: number
}

const CHANNEL_NAME = 'ristoapp-auth'
const REFRESH_LOCK = 'ristoapp-refresh'
const RACE_RETRY_DELAY_MS = 400

/** Messages from other tabs come from outside this tab: validated like any input. */
const channelMessageSchema = z.object({ type: z.literal('logout') })

export const useAuthStore = defineStore('auth', () => {
  // --- State (memory only: never localStorage/sessionStorage, see Spec 09 F1) -----
  const accessToken = ref<string | null>(null)
  const user = ref<AuthUser | null>(null)
  const company = ref<AuthCompany | null>(null)
  // 'unknown' until the first refresh answers (after F5 the app does not know yet)
  const status = ref<SessionStatus>('unknown')

  // --- Derived ------------------------------------------------------------------------
  const isAuthenticated = computed(() => status.value === 'authenticated')
  const role = computed<Role | null>(() => company.value?.role ?? null)
  const hasRole = (...roles: Role[]) => role.value !== null && roles.includes(role.value)

  // --- Password step (Spec 15 §6) ---------------------------------------------------------
  // Never in localStorage, sessionStorage, the URL or history.state: an F5 in the
  // middle of the step goes back to the login (team agreement, decision 5)
  const passwordChallenge = shallowRef<PasswordChallenge | null>(null)

  function startPasswordChallenge(step: ChangePasswordStep, email: string): void {
    // Counted from expires_in with the browser clock, not from the JWT exp: the
    // frontend does not read tokens and the device clock may be wrong (D2)
    passwordChallenge.value = { token: step.challenge_token, email, expiresAt: Date.now() + step.expires_in * 1000 }
  }

  function clearPasswordChallenge(): void {
    passwordChallenge.value = null
  }

  /** A step exists and is still valid, with a margin for the request to arrive. */
  function hasValidPasswordChallenge(now = Date.now()): boolean {
    const challenge = passwordChallenge.value
    return challenge !== null && now < challenge.expiresAt - CHALLENGE_SAFETY_MARGIN_MS
  }

  // --- State changes ----------------------------------------------------------------
  /** Receives only data already validated by authService. */
  function setSession(response: AuthResponse): void {
    accessToken.value = response.access_token
    user.value = response.user
    company.value = response.company
    status.value = 'authenticated'
    // Opening or ending a session ends any pending password step
    clearPasswordChallenge()
  }

  /** The profile was saved (Auth 23): the layout shows the new name without a reload. */
  function setUserName(name: string): void {
    if (user.value) user.value = { ...user.value, name }
  }

  function clearSession(): void {
    clearPasswordChallenge()
    accessToken.value = null
    user.value = null
    company.value = null
    status.value = 'anonymous'
    // Cached data of the previous restaurant must not survive the session
    queryClient.clear()
  }

  // --- Refresh ------------------------------------------------------------------------
  async function requestRefresh(): Promise<AuthResponse> {
    try {
      return await authService.refresh()
    } catch (error) {
      if (toApiError(error).code !== 'REFRESH_RACE') throw error
      // Another tab has just rotated the cookie: retry once, with jitter
      await new Promise((resolve) => setTimeout(resolve, RACE_RETRY_DELAY_MS + Math.random() * 200))
      return authService.refresh()
    }
  }

  async function refresh(): Promise<string> {
    const run = async () => {
      const response = await requestRefresh()
      setSession(response)
      return response.access_token
    }
    try {
      // Web Locks serialize the refresh across tabs, when available
      return navigator.locks ? await navigator.locks.request(REFRESH_LOCK, run) : await run()
    } catch (error) {
      clearSession()
      throw error
    }
  }

  // --- Bootstrap (Spec 12 §6) ----------------------------------------------------------
  const bootstrapError = ref<'offline' | null>(null)
  let bootstrapInFlight: Promise<void> | null = null

  /**
   * Finds out whether there is a session, once per page load.
   * Called by the guard before every navigation; only acts while status = 'unknown'.
   */
  function bootstrap(): Promise<void> {
    if (status.value !== 'unknown') return Promise.resolve()

    bootstrapInFlight ??= (async () => {
      bootstrapError.value = null
      try {
        await refresh()
      } catch (error) {
        if (toApiError(error).code === 'NETWORK_ERROR') {
          // The session may still be valid: only the network is down
          status.value = 'unknown'
          bootstrapError.value = 'offline'
        }
        // Other errors (401 SESSION_INVALID etc.): refresh() already cleared the
        // session and the status is 'anonymous'.
      } finally {
        bootstrapInFlight = null
      }
    })()

    return bootstrapInFlight
  }

  // --- Logout -------------------------------------------------------------------------
  const channel = typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel(CHANNEL_NAME) : null

  async function logout(): Promise<void> {
    try {
      await authService.logout()
    } catch {
      // Local state is cleared even if the server fails (Spec 07 §5.4)
    } finally {
      clearSession()
      channel?.postMessage({ type: 'logout' })
    }
  }

  channel?.addEventListener('message', (event: MessageEvent<unknown>) => {
    if (channelMessageSchema.safeParse(event.data).success) clearSession()
  })

  return {
    accessToken,
    user,
    company,
    status,
    bootstrapError,
    passwordChallenge,
    isAuthenticated,
    role,
    hasRole,
    setSession,
    setUserName,
    clearSession,
    startPasswordChallenge,
    clearPasswordChallenge,
    hasValidPasswordChallenge,
    refresh,
    bootstrap,
    logout,
  }
})
