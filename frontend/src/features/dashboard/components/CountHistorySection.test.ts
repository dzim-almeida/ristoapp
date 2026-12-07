import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { HISTORY_1, HISTORY_8, HISTORY_EMPTY } from '../fixtures'

import CountHistorySection from './CountHistorySection.vue'

function mountSection() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retryDelay: 0 } } })
  return mount(CountHistorySection, { global: { plugins: [[VueQueryPlugin, { queryClient }]] } })
}

describe('CountHistorySection', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('eight cycles: the note, the eight columns and the legend', async () => {
    // Dashboard 14 §12, case 4
    mock.onGet('/dashboard/count-history').reply(200, { success: true, data: HISTORY_8 })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Últimos 8 ciclos · fechamentos de ciclo'))

    expect(wrapper.findAll('button[aria-label]')).toHaveLength(8)
    expect(wrapper.text()).toContain('R$ 13,4 mil')
    expect(wrapper.text()).not.toContain('Novas colunas')
  })

  it('one cycle: the empty places, "sem comparação" on the first column and the footer', async () => {
    // Dashboard 14 §12, case 5
    mock.onGet('/dashboard/count-history').reply(200, { success: true, data: HISTORY_1 })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Último ciclo · fechamento de ciclo'))

    expect(wrapper.findAll('button[aria-label]')).toHaveLength(1)
    expect(wrapper.text()).toContain('sem comparação')
    expect(wrapper.text()).toContain('Novas colunas aparecem')
  })

  it('no cycle: the empty state with its title, not the chart', async () => {
    // Dashboard 14 §12, case 6
    mock.onGet('/dashboard/count-history').reply(200, { success: true, data: HISTORY_EMPTY })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Ainda não há contagens para comparar'))

    expect(wrapper.findAll('button[aria-label]')).toHaveLength(0)
  })
})
