import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { z } from 'zod'

import { queryClient } from '@/shared/api/query-client'

import { authService } from './service'
import { useAuthStore } from './store'
import type { AuthResponse } from './types'

const CHANNEL_NAME = 'ristoapp-auth'

function authResponse(overrides: Partial<AuthResponse> = {}): AuthResponse {
  return {
    access_token: 'access-1',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos', email: 'c@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook' },
    ...overrides,
  }
}

function apiError(status: number, code: string): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code, message: 'x', field: null, details: [] } }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, {}, response)
}

let otherTab: BroadcastChannel

beforeEach(() => {
  setActivePinia(createPinia())
  otherTab = new BroadcastChannel(CHANNEL_NAME)
})

afterEach(() => {
  otherTab.close()
  vi.restoreAllMocks()
  localStorage.clear()
  sessionStorage.clear()
})

describe('useAuthStore', () => {
  it('starts with an unknown, empty session', () => {
    // case 32
    const store = useAuthStore()

    expect(store.status).toBe('unknown')
    expect([store.accessToken, store.user, store.company, store.role]).toEqual([null, null, null, null])
    expect(store.isAuthenticated).toBe(false)
  })

  it('stores a validated session', () => {
    // case 33
    const store = useAuthStore()
    const response = authResponse()

    store.setSession(response)

    expect(store.accessToken).toBe('access-1')
    expect(store.user).toEqual(response.user)
    expect(store.company).toEqual(response.company)
    expect(store.status).toBe('authenticated')
    expect(store.isAuthenticated).toBe(true)
  })

  it('renames the signed-in user, keeping the rest of the session', () => {
    // Auth 23 §4.1: the sidebar and the menu read the session
    const store = useAuthStore()
    store.setSession(authResponse())

    store.setUserName('Carlos A. Silveira')

    expect(store.user?.name).toBe('Carlos A. Silveira')
    expect(store.accessToken).toBe('access-1')
  })

  it('does nothing when renaming without a session', () => {
    const store = useAuthStore()

    store.setUserName('Ninguém')

    expect(store.user).toBeNull()
  })

  it('checks roles against the active company', () => {
    // case 34
    const store = useAuthStore()
    store.setSession(authResponse())

    expect(store.hasRole('admin', 'stockist')).toBe(false)
    expect(store.hasRole('cook')).toBe(true)
  })

  it('clears the session and the query cache', () => {
    // case 35
    const clear = vi.spyOn(queryClient, 'clear')
    const store = useAuthStore()
    store.setSession(authResponse())

    store.clearSession()

    expect([store.accessToken, store.user, store.company]).toEqual([null, null, null])
    expect(store.status).toBe('anonymous')
    expect(clear).toHaveBeenCalledOnce()
  })

  it('refreshes the session and returns the new token', async () => {
    // case 36
    vi.spyOn(authService, 'refresh').mockResolvedValue(authResponse({ access_token: 'access-2' }))
    const store = useAuthStore()

    await expect(store.refresh()).resolves.toBe('access-2')
    expect(store.accessToken).toBe('access-2')
    expect(store.status).toBe('authenticated')
  })

  it('retries once after a refresh race', async () => {
    // case 37
    const refresh = vi
      .spyOn(authService, 'refresh')
      .mockRejectedValueOnce(apiError(409, 'REFRESH_RACE'))
      .mockResolvedValueOnce(authResponse({ access_token: 'access-2' }))
    const store = useAuthStore()

    await expect(store.refresh()).resolves.toBe('access-2')
    expect(refresh).toHaveBeenCalledTimes(2)
  })

  it.each([
    ['case 38: two refresh races', [apiError(409, 'REFRESH_RACE'), apiError(409, 'REFRESH_RACE')]],
    ['case 39: invalid session', [apiError(401, 'SESSION_INVALID')]],
    ['case 40: response outside the contract', [z.string().safeParse(1).error]],
  ])('clears the session when the refresh fails (%s)', async (_name, errors) => {
    const refresh = vi.spyOn(authService, 'refresh')
    for (const error of errors) refresh.mockRejectedValueOnce(error)
    const store = useAuthStore()
    store.setSession(authResponse())

    await expect(store.refresh()).rejects.toBeDefined()

    expect(store.status).toBe('anonymous')
    expect([store.accessToken, store.user, store.company]).toEqual([null, null, null])
    expect(refresh).toHaveBeenCalledTimes(errors.length)
  })

  it('logs out locally and tells the other tabs even if the server is down', async () => {
    // case 41
    vi.spyOn(authService, 'logout').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    const received: unknown[] = []
    otherTab.addEventListener('message', (event) => received.push(event.data))
    const store = useAuthStore()
    store.setSession(authResponse())

    await store.logout()

    expect(store.status).toBe('anonymous')
    await vi.waitFor(() => expect(received).toEqual([{ type: 'logout' }]))
  })

  it('clears the session when another tab logs out', async () => {
    // case 42
    const store = useAuthStore()
    store.setSession(authResponse())

    otherTab.postMessage({ type: 'logout' })

    await vi.waitFor(() => expect(store.status).toBe('anonymous'))
  })

  it('ignores unknown messages on the channel', async () => {
    // case 43
    const store = useAuthStore()
    store.setSession(authResponse())

    otherTab.postMessage({ type: 'outra' })
    otherTab.postMessage('texto')
    // A known message afterwards proves the unknown ones were already delivered
    const probe = new BroadcastChannel(CHANNEL_NAME)
    const delivered = new Promise((resolve) => probe.addEventListener('message', resolve))
    otherTab.postMessage({ type: 'ping' })
    await delivered
    probe.close()

    expect(store.status).toBe('authenticated')
  })

  it('never writes the session to web storage', async () => {
    // case 44
    vi.spyOn(authService, 'refresh').mockResolvedValue(authResponse())
    vi.spyOn(authService, 'logout').mockResolvedValue()
    const store = useAuthStore()

    store.setSession(authResponse())
    await store.refresh()
    await store.logout()

    expect(localStorage.length).toBe(0)
    expect(sessionStorage.length).toBe(0)
  })
})

describe('useAuthStore.bootstrap (Spec 12)', () => {
  const networkError = () => new AxiosError('Network Error', 'ERR_NETWORK')

  it('restores a valid session', async () => {
    // case 01
    vi.spyOn(authService, 'refresh').mockResolvedValue(authResponse())
    const store = useAuthStore()

    await store.bootstrap()

    expect(store.status).toBe('authenticated')
    expect(store.bootstrapError).toBeNull()
  })

  it('ends anonymous when there is no session', async () => {
    // case 02
    vi.spyOn(authService, 'refresh').mockRejectedValue(apiError(401, 'SESSION_INVALID'))
    const store = useAuthStore()

    await store.bootstrap()

    expect(store.status).toBe('anonymous')
    expect(store.bootstrapError).toBeNull()
  })

  it('stays unknown and flags offline on a network error', async () => {
    // case 03
    vi.spyOn(authService, 'refresh').mockRejectedValue(networkError())
    const store = useAuthStore()

    await store.bootstrap()

    expect(store.status).toBe('unknown')
    expect(store.bootstrapError).toBe('offline')
  })

  it('shares one refresh between simultaneous calls', async () => {
    // case 04
    const refresh = vi.spyOn(authService, 'refresh').mockResolvedValue(authResponse())
    const store = useAuthStore()

    await Promise.all([store.bootstrap(), store.bootstrap(), store.bootstrap()])

    expect(refresh).toHaveBeenCalledOnce()
  })

  it('does nothing once the session is known', async () => {
    // case 05
    const refresh = vi.spyOn(authService, 'refresh')
    const store = useAuthStore()
    store.setSession(authResponse())

    await store.bootstrap()

    expect(refresh).not.toHaveBeenCalled()
  })

  it('tries again after being offline', async () => {
    // case 06
    const refresh = vi
      .spyOn(authService, 'refresh')
      .mockRejectedValueOnce(networkError())
      .mockResolvedValueOnce(authResponse())
    const store = useAuthStore()
    await store.bootstrap()

    await store.bootstrap()

    expect(refresh).toHaveBeenCalledTimes(2)
    expect(store.status).toBe('authenticated')
    expect(store.bootstrapError).toBeNull()
  })
})

describe('useAuthStore — password step (Spec 15 §6)', () => {
  const step = { next_step: 'change_password' as const, challenge_token: 'step-token', expires_in: 600 }

  afterEach(() => {
    vi.useRealTimers()
  })

  it('keeps the step until its validity, counted from expires_in', () => {
    // case 14
    vi.useFakeTimers({ now: new Date('2026-10-01T12:00:00Z') })
    const auth = useAuthStore()

    auth.startPasswordChallenge(step, 'funcionario@ristoapp.com.br')

    expect(auth.passwordChallenge).toEqual({
      token: 'step-token',
      email: 'funcionario@ristoapp.com.br',
      expiresAt: Date.now() + 600_000,
    })
  })

  it('treats the step as expired within the 5 s safety margin', () => {
    // case 15
    vi.useFakeTimers({ now: new Date('2026-10-01T12:00:00Z') })
    const auth = useAuthStore()
    auth.startPasswordChallenge(step, 'f@ristoapp.com.br')

    expect(auth.hasValidPasswordChallenge(Date.now() + 594_000)).toBe(true)
    expect(auth.hasValidPasswordChallenge(Date.now() + 596_000)).toBe(false)
  })

  it.each([
    ['setSession (case 16)', (auth: ReturnType<typeof useAuthStore>) => auth.setSession(authResponse())],
    ['clearSession (case 17)', (auth: ReturnType<typeof useAuthStore>) => auth.clearSession()],
  ])('%s ends the step', (_, action) => {
    const auth = useAuthStore()
    auth.startPasswordChallenge(step, 'f@ristoapp.com.br')

    action(auth)

    expect(auth.passwordChallenge).toBeNull()
  })
})
