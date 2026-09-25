import type { AxiosError, AxiosRequestConfig } from 'axios'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from './client'
import { configureSession } from './session'

const mock = new MockAdapter(http)

function errorBody(code: string) {
  return { success: false, error: { code, message: 'x', field: null, details: [] } }
}

const EXPIRED = errorBody('ACCESS_TOKEN_INVALID')

let token: string | null
const refreshSession = vi.fn<() => Promise<string>>()
const onSessionExpired = vi.fn()

/** Like the real store: the refresh renews the session the bridge reads from. */
async function renewSession(): Promise<string> {
  token = 'new-token'
  return token
}

/** Replies 200 only when the request carries the refreshed token. */
function acceptOnlyNewToken(config: AxiosRequestConfig): [number, unknown] {
  return config.headers?.Authorization === 'Bearer new-token'
    ? [200, { ok: true }]
    : [401, EXPIRED]
}

beforeEach(() => {
  token = 'old-token'
  refreshSession.mockReset()
  onSessionExpired.mockReset()
  configureSession({
    getAccessToken: () => token,
    refreshSession,
    onSessionExpired,
  })
})

afterEach(() => {
  mock.reset()
})

describe('http client', () => {
  it('sends credentials and targets /api/v1', () => {
    expect(http.defaults.withCredentials).toBe(true)
    expect(http.defaults.baseURL).toMatch(/\/api\/v1$/)
  })

  it('adds the bearer token when there is a session', async () => {
    // case 01
    mock.onGet('/items').reply(200, {})

    await http.get('/items')

    expect(mock.history.get[0].headers?.Authorization).toBe('Bearer old-token')
  })

  it('sends no Authorization header without a session', async () => {
    // case 02
    token = null
    mock.onGet('/items').reply(200, {})

    await http.get('/items')

    expect(mock.history.get[0].headers?.Authorization).toBeUndefined()
  })

  it('refreshes and repeats the request after an expired access token', async () => {
    // case 03
    refreshSession.mockImplementation(renewSession)
    mock.onGet('/items').reply(acceptOnlyNewToken)

    const response = await http.get('/items')

    expect(response.data).toEqual({ ok: true })
    expect(refreshSession).toHaveBeenCalledOnce()
    expect(mock.history.get).toHaveLength(2)
  })

  it('shares a single refresh between concurrent failures', async () => {
    // case 04
    let finishRefresh!: () => void
    refreshSession.mockReturnValue(
      new Promise((resolve) => (finishRefresh = () => void renewSession().then(resolve))),
    )
    mock.onGet(/\/items\/\d/).reply(acceptOnlyNewToken)

    const pending = [1, 2, 3, 4].map((id) => http.get(`/items/${id}`))
    await vi.waitFor(() => expect(mock.history.get).toHaveLength(4))
    finishRefresh()
    const responses = await Promise.all(pending)

    expect(refreshSession).toHaveBeenCalledOnce()
    expect(responses.map((r) => r.status)).toEqual([200, 200, 200, 200])
    expect(mock.history.get).toHaveLength(8)
  })

  it.each([
    ['case 05: wrong credentials', 401, errorBody('INVALID_CREDENTIALS')],
    ['case 06: 401 with an HTML body', 401, '<html>Unauthorized</html>'],
    ['case 07: forbidden role', 403, errorBody('FORBIDDEN_ROLE')],
    ['conflict', 409, errorBody('REFRESH_RACE')],
    ['validation', 422, errorBody('VALIDATION_ERROR')],
    ['server error', 500, errorBody('INTERNAL_ERROR')],
  ])('does not refresh on %s', async (_name, status, body) => {
    mock.onGet('/items').reply(status, body)

    await expect(http.get('/items')).rejects.toMatchObject({ response: { status } })
    expect(refreshSession).not.toHaveBeenCalled()
  })

  it('does not refresh requests flagged with skipAuthRefresh', async () => {
    // case 08
    mock.onPost('/auth/login').reply(401, EXPIRED)

    await expect(http.post('/auth/login', {}, { skipAuthRefresh: true })).rejects.toBeDefined()
    expect(refreshSession).not.toHaveBeenCalled()
  })

  it('does not refresh again when the repeated request fails with 401', async () => {
    // case 09
    refreshSession.mockImplementation(renewSession)
    mock.onGet('/items').reply(401, EXPIRED)

    const error = (await http.get('/items').catch((e: unknown) => e)) as AxiosError

    expect(error.response?.status).toBe(401)
    expect(refreshSession).toHaveBeenCalledOnce()
    expect(mock.history.get).toHaveLength(2)
  })

  it('expires the session and rejects every waiting request when the refresh fails', async () => {
    // case 10
    let rejectRefresh!: (reason: unknown) => void
    refreshSession.mockReturnValue(new Promise((_, reject) => (rejectRefresh = reject)))
    mock.onGet(/\/items\/\d/).reply(401, EXPIRED)

    const pending = [1, 2, 3].map((id) => http.get(`/items/${id}`).catch((e: unknown) => e))
    await vi.waitFor(() => expect(mock.history.get).toHaveLength(3))
    rejectRefresh(new Error('session invalid'))
    const errors = (await Promise.all(pending)) as AxiosError[]

    expect(errors.map((e) => e.response?.status)).toEqual([401, 401, 401])
    expect(onSessionExpired).toHaveBeenCalled()
    expect(refreshSession).toHaveBeenCalledOnce()
  })

  it('starts a new refresh after a completed cycle', async () => {
    // case 11
    refreshSession.mockImplementation(renewSession)
    mock.onGet('/items').reply(acceptOnlyNewToken)

    await http.get('/items')
    token = 'old-token' // the new token expires too
    await http.get('/items')

    expect(refreshSession).toHaveBeenCalledTimes(2)
  })
})
