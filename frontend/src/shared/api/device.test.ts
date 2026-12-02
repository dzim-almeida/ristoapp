import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from './client'
import { clearDeviceState, deviceHttp, deviceState, setDeviceHandlers, setDeviceState } from './device'
import { configureSession } from './session'

const mock = new MockAdapter(deviceHttp)

function errorBody(code: string) {
  return { success: false, error: { code, message: 'x', field: null, details: [] } }
}

const onNotPaired = vi.fn()
const onRevoked = vi.fn()
const refreshSession = vi.fn<() => Promise<string>>()

beforeEach(() => {
  setDeviceHandlers({ onNotPaired, onRevoked })
  // A user session in the same browser: the device client must never touch it
  configureSession({ getAccessToken: () => 'user-token', refreshSession, onSessionExpired: vi.fn() })
  setDeviceState({ id: 'd1', name: 'Bancada quente', status: 'active' })
})

afterEach(() => {
  mock.reset()
  vi.clearAllMocks()
  setDeviceHandlers(null)
  clearDeviceState()
})

describe('deviceHttp', () => {
  it('sends cookies, no Authorization, to the operational routes', async () => {
    // NAV-02 · case 1
    mock.onGet('/device').reply(200, { ok: true })

    await deviceHttp.get('/device')

    const [request] = mock.history.get
    expect(request!.withCredentials).toBe(true)
    expect(request!.headers?.Authorization).toBeUndefined()
    expect(deviceHttp.defaults.baseURL).toMatch(/\/api\/v1\/operational$/)
    expect(http.defaults.baseURL).toMatch(/\/api\/v1$/) // the app client stays as it is
  })

  it('calls onRevoked on DEVICE_REVOKED and never renews a session', async () => {
    // NAV-02 · case 2
    mock.onGet('/operators').reply(401, errorBody('DEVICE_REVOKED'))

    await expect(deviceHttp.get('/operators')).rejects.toMatchObject({ response: { status: 401 } })

    expect(onRevoked).toHaveBeenCalledTimes(1)
    expect(onNotPaired).not.toHaveBeenCalled()
    expect(refreshSession).not.toHaveBeenCalled()
    expect(deviceState.name).toBeNull()
  })

  it('calls onNotPaired on DEVICE_NOT_PAIRED', async () => {
    // NAV-02 · case 2
    mock.onGet('/device').reply(401, errorBody('DEVICE_NOT_PAIRED'))

    await expect(deviceHttp.get('/device')).rejects.toBeTruthy()

    expect(onNotPaired).toHaveBeenCalledTimes(1)
    expect(onRevoked).not.toHaveBeenCalled()
  })

  it.each(['DEVICE_NOT_PAIRED', 'DEVICE_REVOKED'])('leaves %s to the caller with skipDeviceHandlers', async (code) => {
    // Settings 05 revision 1: a settings page reads the device without leaving the page
    mock.onGet('/device').reply(401, errorBody(code))

    await expect(deviceHttp.get('/device', { skipDeviceHandlers: true })).rejects.toBeTruthy()

    expect(onNotPaired).not.toHaveBeenCalled()
    expect(onRevoked).not.toHaveBeenCalled()
    // The state of a device in use is not touched either
    expect(deviceState.name).toBe('Bancada quente')
  })

  it('leaves other errors to the caller', async () => {
    mock.onPost('/production/orders').reply(403, errorBody('INVALID_PIN'))

    await expect(deviceHttp.post('/production/orders')).rejects.toBeTruthy()

    expect(onNotPaired).not.toHaveBeenCalled()
    expect(onRevoked).not.toHaveBeenCalled()
    expect(deviceState.name).toBe('Bancada quente')
  })
})
