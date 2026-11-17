import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { deviceHttp, deviceState, setDeviceHandlers } from '@/shared/api/device'

import { DEVICE_PAIR_ROUTE_NAME, DEVICE_REVOKED_ROUTE_NAME, forgetDevice, installDeviceGuard } from './guard'

const mock = new MockAdapter(deviceHttp)
const page = { render: () => null }
const device = { device: true, public: true }

function errorBody(code: string) {
  return { success: false, error: { code, message: 'x', field: null, details: [] } }
}

const DEVICE = { success: true, data: { id: '00000000-0000-4000-8000-000000000001', name: 'Bancada quente', status: 'active' } }

let router: Router

beforeEach(() => {
  forgetDevice()
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/dispositivo/parear', name: DEVICE_PAIR_ROUTE_NAME, component: page, meta: device },
      { path: '/dispositivo/desativado', name: DEVICE_REVOKED_ROUTE_NAME, component: page, meta: device },
      { path: '/dispositivo', name: 'dispositivo', component: page, meta: device, children: [{ path: 'producoes', name: 'producoes', component: page, meta: device }] },
      { path: '/painel', name: 'painel', component: page },
    ],
  })
  installDeviceGuard(router)
})

afterEach(() => {
  mock.reset()
  setDeviceHandlers(null)
})

describe('device guard', () => {
  it('sends an unpaired device to the pairing', async () => {
    // Operational 08 · case 1
    mock.onGet('/device').reply(401, errorBody('DEVICE_NOT_PAIRED'))
    await router.push('/dispositivo/producoes')
    expect(router.currentRoute.value.name).toBe(DEVICE_PAIR_ROUTE_NAME)
  })

  it('sends a revoked device to the deactivated screen', async () => {
    // Operational 08 · case 2
    mock.onGet('/device').reply(401, errorBody('DEVICE_REVOKED'))
    await router.push('/dispositivo/producoes')
    expect(router.currentRoute.value.name).toBe(DEVICE_REVOKED_ROUTE_NAME)
  })

  it('fills the device state and asks once while it is fresh', async () => {
    mock.onGet('/device').reply(200, DEVICE)
    await router.push('/dispositivo/producoes')
    await router.push('/dispositivo')

    expect(router.currentRoute.value.name).toBe('dispositivo')
    expect(deviceState.name).toBe('Bancada quente')
    expect(mock.history.get).toHaveLength(1)
  })

  it('leaves the app routes and the entry screens alone', async () => {
    await router.push('/painel')
    await router.push('/dispositivo/parear')
    expect(mock.history.get).toHaveLength(0)
  })

  it('goes to the deactivated screen when a read meets DEVICE_REVOKED', async () => {
    // Operational 08 · case 6
    mock.onGet('/device').reply(200, DEVICE)
    mock.onGet('/production/orders').reply(401, errorBody('DEVICE_REVOKED'))
    await router.push('/dispositivo/producoes')

    await deviceHttp.get('/production/orders').catch(() => undefined)
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(router.currentRoute.value.name).toBe(DEVICE_REVOKED_ROUTE_NAME)
    expect(deviceState.id).toBeNull()
  })
})
