import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { clearDeviceState, deviceHttp, deviceState } from '@/shared/api/device'
import { ApiError } from '@/shared/api/errors'

import { normalizePairingCode } from '../schemas/pair.schema'
import { deviceService } from '../service'
import DevicePairView from './DevicePairView.vue'
import DeviceRevokedView from './DeviceRevokedView.vue'

const mock = new MockAdapter(deviceHttp)

// The mock adapter's error is not an AxiosError of the app: errors come as ApiError (docs/_shared/learn)
function rejectWith(error: ApiError) {
  vi.spyOn(deviceService, 'pair').mockRejectedValue(error)
}

let router: Router
let wrapper: VueWrapper | undefined

async function mountPair() {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/dispositivo/parear', name: 'dispositivo-parear', component: DevicePairView },
      { path: '/dispositivo', name: 'dispositivo', component: { render: () => null } },
    ],
  })
  await router.push('/dispositivo/parear')
  wrapper = mount(DevicePairView, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] },
  })
  await flushPromises()
}

async function submit(code: string) {
  const input = document.querySelector<HTMLInputElement>('input[name="code"]')!
  input.value = code
  input.dispatchEvent(new Event('input'))
  await flushPromises()
  document.querySelector<HTMLFormElement>('form')!.requestSubmit()
  await flushPromises()
}

const text = () => document.body.textContent ?? ''

beforeEach(() => clearDeviceState())

afterEach(() => {
  vi.restoreAllMocks()
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  mock.reset()
})

describe('DevicePairView', () => {
  it('normalizes the typed code before sending it', async () => {
    // Operational 08 · case 3
    expect(normalizePairingCode('k7p-2m9')).toBe('K7P2M9')
    mock.onPost('/pair').reply(200, { success: true, data: { device: { id: '00000000-0000-4000-8000-000000000001', name: 'Bancada quente' } } })
    await mountPair()

    await submit('k7p-2m9')

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ code: 'K7P2M9' })
  })

  it('shows the single message for a wrong code', async () => {
    // Operational 08 · case 4
    rejectWith(new ApiError(400, 'INVALID_PAIRING_CODE', 'Código inválido ou expirado.', { code: 'Código inválido ou expirado.' }))
    await mountPair()

    await submit('ZZZZZZ')

    expect(text()).toContain('Código inválido ou expirado. Confira os caracteres ou peça um novo código.')
    expect(text()).not.toMatch(/tentativa/i)
  })

  it('shows the time the pairing comes back after too many errors', async () => {
    // Operational 08 · case 4
    const until = new Date(2026, 10, 13, 15, 42).toISOString()
    rejectWith(new ApiError(423, 'PAIRING_BLOCKED', 'Muitas tentativas.', { locked_until: until }))
    await mountPair()

    await submit('K7P2M9')

    expect(text()).toContain('Pareamento bloqueado')
    expect(text()).toContain('15:42')
  })

  it('fills the device state and opens the device area on success', async () => {
    // Operational 08 · case 5
    mock.onPost('/pair').reply(200, { success: true, data: { device: { id: '00000000-0000-4000-8000-000000000001', name: 'Bancada quente' } } })
    await mountPair()

    await submit('K7P2M9')

    expect(deviceState.name).toBe('Bancada quente')
    expect(router.currentRoute.value.name).toBe('dispositivo')
    expect(JSON.stringify({ ...localStorage })).not.toContain('odt_')
  })

  it('refuses a malformed code without calling the API', async () => {
    await mountPair()
    await submit('K7P')
    expect(mock.history.post).toHaveLength(0)
    expect(text()).toContain('O código tem 6 letras e números')
  })
})

describe('DeviceRevokedView', () => {
  it('tells the device to ask the admin for a new code, with no action', () => {
    wrapper = mount(DeviceRevokedView, { attachTo: document.body })
    expect(text()).toContain('Dispositivo desativado')
    expect(text()).toContain('Peça ao administrador para gerar um novo código para este aparelho.')
    expect(document.querySelector('button')).toBeNull()
  })
})
