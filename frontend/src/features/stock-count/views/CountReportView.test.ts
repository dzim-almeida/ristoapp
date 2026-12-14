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
import { executionDetail, PARTIAL_REPORT, REPORT } from '../test-support/fixtures'
import { requireAdmin } from '../route'
import { stockCountService } from '../service'
import { signIn } from '../test-support/test-utils'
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
  it('opens for the admin with the CMV of the cycle and the consumption by item; the stockist goes back to the overview', async () => {
    // Stock-Count 32 · case 13 (G01i-1)
    const getReport = await mountView(REPORT)
    expect(getReport).toHaveBeenCalledWith(ID)
    expect(wrapper!.get('h1').text()).toBe('Relatório da contagem')
    expect(wrapper!.get('[data-part="report-code"]').text()).toBe('CT-0031')
    expect(wrapper!.get('[data-part="report-subtitle"]').text()).toBe('CMV fechado: soma do consumo de cada insumo no ciclo.')
    expect(wrapper!.get('[data-part="cycle-seal"]').text()).toBe('CMV fechado')
    // Stock-Count 34 · case 21
    expect(wrapper!.get('[data-part="cycle-cmv"] [data-part="ring-composition"] [data-part="ring-total"]').text()).toBe('Total R$ 775,70')
    expect(wrapper!.find('[data-part="bridge"]').exists()).toBe(false)
    expect(wrapper!.findAll('[data-part="report-consumption"] tbody tr')).toHaveLength(5)
    // Out with the decision 147 and the group 2 of the round 5: cards, "Bruto e revenda", "Produzido", returns
    for (const part of ['report-cards', 'report-raw', 'report-semi', 'report-returns', 'no-sales']) expect(wrapper!.find(`[data-part="${part}"]`).exists()).toBe(false)
    // "Não explicado" is back as a slice of the composition (Stock-Count 34), not as a sales comparison
    expect(wrapper!.text()).not.toMatch(/Esperado vendas|CMV da semana/)
    // "Ver CMV por período" waits for the route of Stock-Count 24
    expect(wrapper!.find('[data-part="period-cmv"]').exists()).toBe(false)
    wrapper!.unmount()

    await mountView(REPORT, 'stockist')
    expect(router.currentRoute.value.name).toBe(OVERVIEW_ROUTE_NAME)
  })

  it('shows a partial count as a notice without value and the consumed items, with no CMV button', async () => {
    // Stock-Count 32 · case 13 (§10.7; G02n, approved 2026-12-07)
    await mountView(PARTIAL_REPORT, 'admin', true)
    expect(wrapper!.get('[data-part="report-subtitle"]').text()).toBe('Contagem parcial · consumo dos itens contados, entre a medição anterior e a atual.')
    expect(wrapper!.get('[data-part="partial-notice"]').text()).toContain('O CMV só fecha com uma contagem completa. Abaixo, o consumo dos 5 itens contados.')
    expect(wrapper!.find('[data-part="cycle-status"]').exists()).toBe(false)
    // Stock-Count 34 · case 22
    expect(wrapper!.find('[data-part="cycle-cmv"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="report-consumption"]').text()).toContain('Consumo dos itens contados')
    expect(wrapper!.find('[data-part="share"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="period-cmv"]').exists()).toBe(false)
    wrapper!.unmount()
  })

  it('tells why a count has no cycle, with the texts of the spec and without the consumption table', async () => {
    // Stock-Count 32 · case 13 (§10.7)
    const cases = [
      [{ ...REPORT, cycle: null, cycle_status: 'first_closing' as const }, 'Primeiro fechamento: o CMV começa no próximo.'],
      [{ ...REPORT, cycle: null, cycle_status: 'incomplete' as const }, 'Ciclo incompleto: faltam insumos sem medição.'],
    ] as const
    for (const [report, message] of cases) {
      await mountView(report)
      expect(wrapper!.get('[data-part="cycle-status"]').text()).toBe(message)
      expect(wrapper!.find('[data-part="report-consumption"]').exists()).toBe(false)
      expect(wrapper!.find('[data-part="eq-value"]').exists()).toBe(false)
      wrapper!.unmount()
    }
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
    expect(wrapper!.find('[data-part="report-consumption"]').exists()).toBe(true)
  })

  it('warns when an item has no average cost, and says nothing of sales', async () => {
    // Stock-Count 21 · case 10
    const items = REPORT.items.map((item) => ({ ...item, expected: null, expected_value: null, cost_missing: item.kind === 'semi_prepared' }))
    await mountView({ ...REPORT, items })
    expect(wrapper!.find('[data-part="no-sales"]').exists()).toBe(false)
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
