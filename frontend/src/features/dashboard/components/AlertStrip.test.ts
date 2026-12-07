import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { PURCHASES_EMPTY, PURCHASES_READY, STOCK_EMPTY, STOCK_READY } from '../fixtures'

import AlertStrip from './AlertStrip.vue'

function mountStrip() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retryDelay: 0 } } })
  return mount(AlertStrip, { global: { plugins: [[VueQueryPlugin, { queryClient }]] } })
}

describe('AlertStrip', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
    vi.restoreAllMocks()
  })

  it('shows the alerts above zero, in a region named "Pede ação hoje"', async () => {
    // Dashboard 15 §10, case 2
    mock.onGet('/dashboard/stock').reply(200, { success: true, data: STOCK_READY })
    mock.onGet('/dashboard/purchases-pending').reply(200, { success: true, data: PURCHASES_READY })
    const wrapper = mountStrip()
    await vi.waitFor(() => expect(wrapper.text()).toContain('4 insumos zerados'))

    expect(wrapper.find('section').attributes('aria-label')).toBe('Pede ação hoje')
    expect(wrapper.text()).toContain('Fechamento incompleto')
  })

  it('no alert: the strip is not rendered', async () => {
    // Dashboard 15 §10, case 3 (decision 73)
    mock.onGet('/dashboard/stock').reply(200, { success: true, data: STOCK_EMPTY })
    mock.onGet('/dashboard/purchases-pending').reply(200, { success: true, data: PURCHASES_EMPTY })
    const wrapper = mountStrip()
    await vi.waitFor(() => expect(mock.history.get.length).toBeGreaterThanOrEqual(2))
    await vi.waitFor(() => expect(wrapper.find('section').exists()).toBe(false))
  })

  it('one answer failed: the other side still shows, with the text and the retry', async () => {
    // Dashboard 15 §10, case 4 (frame S5)
    mock.onGet('/dashboard/stock').reply(200, { success: true, data: STOCK_READY })
    mock.onGet('/dashboard/purchases-pending').reply(500, { success: false, error: { code: 'INTERNAL', message: 'x', field: null, details: [] } })
    const wrapper = mountStrip()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Não foi possível ver todos os avisos.'))

    expect(wrapper.text()).toContain('4 insumos zerados')
    expect(wrapper.text()).toContain('Tentar novamente')
  })
})
