import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { http } from '@/shared/api/client'
import { ApiError } from '@/shared/api/errors'
import { configureSession } from '@/shared/api/session'

import { CONTEXT_8_CYCLES, FINANCIAL_READY, HISTORY_8, PRODUCTION_COUNT_READY, PURCHASES_READY, SALES_MENU_READY, STOCK_READY } from '../fixtures'
import { dashboardService } from '../service'

import DashboardView from './DashboardView.vue'

const SECTIONS = ['financial', 'count-history', 'stock', 'sales-menu', 'production-count', 'purchases-pending'] as const

function mountView() {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
  })
  // retryDelay 0: the one retry of each query must not hold the tests
  const queryClient = new QueryClient({ defaultOptions: { queries: { retryDelay: 0 } } })
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', name: 'painel', component: { render: () => null } }] })
  const wrapper = mount(DashboardView, { global: { plugins: [[VueQueryPlugin, { queryClient }], router] } })
  return { wrapper, router }
}

describe('DashboardView', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
    mock.onGet('/dashboard/context').reply(200, { success: true, data: CONTEXT_8_CYCLES })
    mock.onGet('/dashboard/financial').reply(200, { success: true, data: FINANCIAL_READY })
    mock.onGet('/dashboard/stock').reply(200, { success: true, data: STOCK_READY })
    mock.onGet('/dashboard/count-history').reply(200, { success: true, data: HISTORY_8 })
    mock.onGet('/dashboard/sales-menu').reply(200, { success: true, data: SALES_MENU_READY })
    mock.onGet('/dashboard/production-count').reply(200, { success: true, data: PRODUCTION_COUNT_READY })
    mock.onGet('/dashboard/purchases-pending').reply(200, { success: true, data: PURCHASES_READY })
    for (const name of SECTIONS.filter((name) => name !== 'financial')) mock.onGet(`/dashboard/${name}`).reply(200, { success: true, data: { ok: true } })
  })

  afterEach(() => {
    mock.restore()
  })

  it('first load: the skeleton, and no header yet', () => {
    // Dashboard 07 §12, case 15 (the first load)
    mock.reset()
    mock.onGet().reply(() => new Promise(() => {}))
    const { wrapper } = mountView()

    expect(wrapper.find('[aria-label="Carregando o painel"]').exists()).toBe(true)
    expect(wrapper.find('h1').exists()).toBe(false)
  })

  it('then the header and the sections, in the order of the page', async () => {
    const { wrapper } = mountView()
    await flushPromises()

    const labels = wrapper.findAll('h2').map((heading) => heading.text())
    expect(labels).toEqual([
      'VISÃO FINANCEIRA',
      'EVOLUÇÃO POR CONTAGEM',
      'VALOR E SAÚDE DO ESTOQUE',
      'VENDAS E CARDÁPIO',
      'PRODUÇÃO E CONTAGENS',
      'COMPRAS E PENDÊNCIAS',
    ])
    expect(wrapper.find('h1').text()).toBe('Visão Geral da Empresa')
  })

  it('a section that fails shows its error and leaves the others', async () => {
    // Dashboard 07 §12, case 16
    mock.onGet('/dashboard/stock').reply(500, { success: false, error: { code: 'INTERNAL', message: 'x', field: null, details: [] } })
    const { wrapper } = mountView()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Não foi possível carregar o estoque'))
    expect(wrapper.text()).toContain('CMV do período')
    expect(wrapper.text()).toContain('VENDAS E CARDÁPIO')
  })

  it('a failed financial answer hides the four cards of the top', async () => {
    mock.onGet('/dashboard/financial').reply(500, { success: false, error: { code: 'INTERNAL', message: 'x', field: null, details: [] } })
    const { wrapper } = mountView()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Não foi possível carregar o financeiro do ciclo'))
    expect(wrapper.text()).not.toContain('CMV do período')
  })

  it('403 FORBIDDEN_ROLE in a section shows the access denied of the frame S6', async () => {
    // Dashboard 07 §12, case 17
    // The client's AxiosError from the mock adapter is another instance than the one toApiError checks,
    // so the boundary of the service throws the ApiError the real client would produce
    vi.spyOn(dashboardService, 'getSection').mockImplementation(async (name) => {
      if (name === 'stock') throw new ApiError(403, 'FORBIDDEN_ROLE', 'x')
      if (name === 'financial') return FINANCIAL_READY
      if (name === 'sales-menu') return SALES_MENU_READY
      if (name === 'production-count') return PRODUCTION_COUNT_READY
      if (name === 'purchases-pending') return PURCHASES_READY
      return { ok: true }
    })
    const { wrapper } = mountView()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Você não tem acesso ao painel'))
    expect(wrapper.find('h1').text()).toBe('Você não tem acesso ao painel')
  })

  it('does not change the address while in use', async () => {
    // Dashboard 07 §12, case 18
    const { router } = mountView()
    await router.isReady()
    const before = router.currentRoute.value.fullPath
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe(before)
    expect(router.currentRoute.value.query).toEqual({})
  })
})
