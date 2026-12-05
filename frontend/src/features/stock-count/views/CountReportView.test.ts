import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { CMV_ROUTE_NAME, OVERVIEW_ROUTE_NAME, REPORT_ROUTE_NAME, RESULT_ROUTE_NAME } from '../constants'
import { executionDetail, REPORT } from '../fixtures'
import { requireAdmin } from '../route'
import { stockCountService } from '../service'
import { signIn } from '../test-utils'
import CountReportView from './CountReportView.vue'

const ID = REPORT.execution.id
let wrapper: VueWrapper | undefined
let router: Router

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountView(report: typeof REPORT | Error, role: Role = 'admin', withCmv = false) {
  signIn(role)
  vi.spyOn(stockCountService, 'getExecution').mockResolvedValue(executionDetail({ status: 'completed' }))
  const getReport = report instanceof Error ? vi.spyOn(stockCountService, 'getReport').mockRejectedValue(report) : vi.spyOn(stockCountService, 'getReport').mockResolvedValue(report)
  const empty = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: empty },
      { path: '/contagem/execucoes/:executionId/resultado', name: RESULT_ROUTE_NAME, component: empty },
      { path: '/contagem/execucoes/:executionId/relatorio', name: REPORT_ROUTE_NAME, component: CountReportView, beforeEnter: requireAdmin },
      ...(withCmv ? [{ path: '/contagem/cmv', name: CMV_ROUTE_NAME, component: empty }] : []),
    ],
  })
  await router.push(`/contagem/execucoes/${ID}/relatorio`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
  return getReport
}

describe('CountReportView', () => {
  it('opens for the admin with the week, the cards and the three blocks; the stockist goes back to the overview', async () => {
    // Stock-Count 21 · case 9
    const getReport = await mountView(REPORT)
    expect(getReport).toHaveBeenCalledWith(ID)
    expect(wrapper!.get('h1').text()).toBe('Relatório da contagem')
    expect(wrapper!.get('[data-part="report-subtitle"]').text()).toBe('Bebidas e Bar · CT-0031 · consumo de cada insumo entre a medição anterior e a atual.')
    // Stock-Count 32 · case 5
    expect(wrapper!.get('[data-part="report-period"]').text()).toBe('Período: 23/11 a 29/11')
    expect(wrapper!.get('[data-part="week-seal"]').text()).toBe('Exato')
    expect(wrapper!.find('[data-part="report-cards"]').exists()).toBe(true)
    expect(wrapper!.findAll('[data-part="report-raw"] tbody tr')).toHaveLength(4)
    expect(wrapper!.findAll('[data-part="report-semi"] tbody tr')).toHaveLength(1)
    expect(wrapper!.find('[data-part="report-returns"]').exists()).toBe(true)
    // "Ver CMV por período" waits for the route of Stock-Count 24
    expect(wrapper!.find('[data-part="period-cmv"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="no-sales"]').exists()).toBe(false)
    wrapper!.unmount()

    await mountView(REPORT, 'stockist')
    expect(router.currentRoute.value.name).toBe(OVERVIEW_ROUTE_NAME)
  })

  it('tells a reversed count with the text of the API, and a network failure with "Tentar novamente"', async () => {
    // Stock-Count 21 · case 10
    await mountView(new ApiError(409, 'COUNT_REVERSED', 'Esta contagem foi estornada e não tem relatório.'))
    expect(wrapper!.get('[data-part="report-reversed"]').text()).toContain('Contagem estornada')
    expect(wrapper!.get('[data-part="report-reversed"]').text()).toContain('Esta contagem foi estornada e não tem relatório.')
    wrapper!.unmount()

    const getReport = await mountView(new Error('network'))
    expect(wrapper!.get('[data-part="report-error"]').text()).toContain('Não foi possível carregar o relatório')
    getReport.mockResolvedValue(REPORT)
    await wrapper!.get('[data-part="report-error"] button').trigger('click')
    await flushPromises()
    expect(wrapper!.find('[data-part="report-raw"]').exists()).toBe(true)
  })

  it('shows the notices of G06: without sales and without cost', async () => {
    // Stock-Count 21 · case 10
    const items = REPORT.items.map((item) => ({ ...item, expected: null, expected_value: null, cost_missing: item.kind === 'semi_prepared' }))
    await mountView({ ...REPORT, items })
    expect(wrapper!.get('[data-part="no-sales"]').text()).toContain('Sem vendas para comparar')
    expect(wrapper!.get('[data-part="cost-missing"]').text()).toBe('Há insumo sem custo médio: o CMV pode estar menor.')
  })

  it('goes back to the result, and to the period CMV once it exists', async () => {
    // Stock-Count 21 · case 11
    await mountView(REPORT, 'admin', true)
    await wrapper!.get('[data-part="back-to-result"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(RESULT_ROUTE_NAME)
    expect(router.currentRoute.value.params.executionId).toBe(ID)
    await router.push(`/contagem/execucoes/${ID}/relatorio`)
    await flushPromises()
    await wrapper!.get('[data-part="period-cmv"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(CMV_ROUTE_NAME)
    // Stock-Count 24: on the week of the report
    expect(router.currentRoute.value.query).toEqual({ modo: 'livre', de: '2026-11-22', ate: '2026-11-29' })
  })
})
