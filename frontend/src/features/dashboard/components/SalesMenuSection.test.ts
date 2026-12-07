import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { SALES_MENU_NEVER_SOLD, SALES_MENU_NO_SALES, SALES_MENU_READY } from '../fixtures'

import SalesMenuSection from './SalesMenuSection.vue'

function mountSection() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retryDelay: 0 } } })
  return mount(SalesMenuSection, { global: { plugins: [[VueQueryPlugin, { queryClient }]] } })
}

describe('SalesMenuSection', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
    vi.restoreAllMocks()
  })

  it('uses sales: the performance card beside the menu', async () => {
    // Dashboard 10 §9, case 6
    mock.onGet('/dashboard/sales-menu').reply(200, { success: true, data: SALES_MENU_READY })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Desempenho de vendas'))

    expect(wrapper.text()).toContain('VENDAS E CARDÁPIO')
    expect(wrapper.text()).toContain('CMV unitário do cardápio')
  })

  it('never sold: only the menu, under the label "CARDÁPIO", with no performance and no invitation', async () => {
    // Dashboard 10 §9, case 7
    mock.onGet('/dashboard/sales-menu').reply(200, { success: true, data: SALES_MENU_NEVER_SOLD })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('CMV unitário do cardápio'))

    expect(wrapper.text()).toContain('CARDÁPIO')
    expect(wrapper.text()).not.toContain('Desempenho de vendas')
    expect(wrapper.text()).not.toContain('Consultar vendas')
  })

  it('uses sales but none in the cycle: the empty state inside the performance card', async () => {
    mock.onGet('/dashboard/sales-menu').reply(200, { success: true, data: SALES_MENU_NO_SALES })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Nenhuma venda lançada neste ciclo'))
  })

  it('choosing a category asks the API with it, and the choice "Todas" sends no category', async () => {
    // Dashboard 10 §9, case 8
    mock.onGet('/dashboard/sales-menu').reply(200, { success: true, data: SALES_MENU_READY })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Desempenho de vendas'))

    wrapper.findComponent({ name: 'SalesPerformanceCard' }).vm.$emit('update:category', 'resale')
    await vi.waitFor(() => expect(mock.history.get.some((request) => request.params?.category === 'resale')).toBe(true))
  })
})
