import MockAdapter from 'axios-mock-adapter'
import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { deviceHttp, setDeviceHandlers } from '@/shared/api/device'

import StationView from './StationView.vue'
import { button, mountSettingsPage, unmountSettingsPage } from './settings-test-utils'

vi.mock('@/shared/composables/useLabelPrint', () => ({
  useLabelPrint: () => ({ print: vi.fn().mockResolvedValue(undefined), printing: { value: false } }),
}))

const device = new MockAdapter(deviceHttp)
const deviceText = () => document.querySelector('[data-part="device"]')?.textContent ?? ''

afterEach(() => {
  device.reset()
  setDeviceHandlers(null)
  unmountSettingsPage()
  vi.restoreAllMocks()
})

describe('StationView', () => {
  it('shows the device paired with its name', async () => {
    // Settings 05 case 4
    device.onGet('/device').reply(200, { success: true, data: { id: '1b4e28ba-2fa1-41d2-883f-0016d3cca427', name: 'Tablet da cozinha', status: 'active' } })
    await mountSettingsPage(StationView)

    expect(deviceText()).toContain('Pareado como Tablet da cozinha')
    expect(deviceText()).toContain('Ativo')
  })

  it('offers the pairing on a 401, without leaving the page', async () => {
    // Settings 05 case 4 and revision 1: the global pairing handler is not called
    const onNotPaired = vi.fn()
    setDeviceHandlers({ onNotPaired, onRevoked: vi.fn() })
    device.onGet('/device').reply(401, { success: false, error: { code: 'DEVICE_NOT_PAIRED', message: 'x', field: null, details: [] } })
    const { router } = await mountSettingsPage(StationView)

    expect(deviceText()).toContain('Este aparelho não é um dispositivo operacional')
    expect(deviceText()).toContain('Para usar como aparelho da cozinha, peça ao administrador um código de pareamento.')
    expect(onNotPaired).not.toHaveBeenCalled()

    button('Parear este aparelho')!.click()
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/dispositivo/parear')
  })
})
