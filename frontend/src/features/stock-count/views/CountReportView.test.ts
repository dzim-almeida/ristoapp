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
import { COUNT_REPORT_ITEMS, COUNT_REPORT_SUMMARY, executionDetail, PARTIAL_REPORT, REPORT, validatedCount } from '../test-support/fixtures'
import { requireAdmin } from '../route'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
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
  vi.unstubAllGlobals()
})

/** The answers of the tab "Contagem"; a test changes them after this. */
function mockCount(completeness: 'complete' | 'partial' = 'complete') {
  return {
    execution: vi
      .spyOn(stockCountService, 'getExecution')
      .mockResolvedValue(executionDetail({ status: 'completed', completeness, cut_at: REPORT.cut_at, accuracy: COUNT_REPORT_SUMMARY.accuracy })),
    summary: vi.spyOn(stockCountService, 'getResultSummary').mockResolvedValue(COUNT_REPORT_SUMMARY),
    items: vi.spyOn(stockCountService, 'listAllResultItems').mockResolvedValue(COUNT_REPORT_ITEMS),
    previous: vi.spyOn(stockCountService, 'listPreviousCounts').mockResolvedValue([{ ...validatedCount(15, '26.5'), accuracy: '26.5' }]),
  }
}

async function mountView(report: typeof REPORT | Error, role: Role = 'admin', withCmv = false, query = '', change?: (mocks: ReturnType<typeof mockCount>) => void) {
  signIn(role)
  const mocks = mockCount(report instanceof Error ? 'complete' : report.completeness)
  change?.(mocks)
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
  await router.push(`/contagem/execucoes/${ID}/relatorio${query}`)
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
    const getReport = await mountView(REPORT, 'admin', false, '?aba=ciclo')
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
    expect(wrapper!.get('[data-part="report-subtitle"]').text()).toBe('Contagem parcial · Câmara fria — sexta')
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
      await mountView(report, 'admin', false, '?aba=ciclo')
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

    const getReport = await mountView(new Error('network'), 'admin', false, '?aba=ciclo')
    expect(wrapper!.get('[data-part="report-error"]').text()).toContain('Não foi possível carregar o relatório')
    getReport.mockResolvedValue(REPORT)
    await wrapper!.get('[data-part="report-error"] button').trigger('click')
    await flushPromises()
    expect(wrapper!.find('[data-part="report-consumption"]').exists()).toBe(true)
  })

  it('warns when an item has no average cost, and says nothing of sales', async () => {
    // Stock-Count 21 · case 10
    const items = REPORT.items.map((item) => ({ ...item, expected: null, expected_value: null, cost_missing: item.kind === 'semi_prepared' }))
    await mountView({ ...REPORT, items }, 'admin', false, '?aba=ciclo')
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

  // --- the tab "Contagem" (Stock-Count 67) ---------------------------------------------------------

  const part = (name: string) => wrapper!.find(`[data-part="${name}"]`)
  const text = (name: string) => wrapper!.get(`[data-part="${name}"]`).text()
  const tabs = () => wrapper!.findAll('[data-part="report-tabs"] [role="radio"]')

  it('opens on the count and keeps the tab in the URL', async () => {
    // Case 07
    await mountView(REPORT)
    expect(tabs().map((tab) => tab.text())).toEqual(['Contagem', 'Ciclo'])
    expect(part('count-report').exists()).toBe(true)
    expect(part('cycle-report').exists()).toBe(false)
    expect(text('report-subtitle')).toBe('Contagem completa · Câmara fria — sexta')

    await tabs()[1]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ aba: 'ciclo' })
    expect(part('cycle-cmv').exists()).toBe(true)
    expect(part('count-report').exists()).toBe(false)

    await tabs()[0]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
    expect(part('count-report').exists()).toBe(true)
  })

  it('opens on the count with an unknown tab, and has no tabs when the count closes no cycle', async () => {
    // Cases 07 and 11
    await mountView(REPORT, 'admin', false, '?aba=outra')
    expect(part('count-report').exists()).toBe(true)
    wrapper!.unmount()

    await mountView(PARTIAL_REPORT, 'admin', false, '?aba=ciclo')
    expect(part('report-tabs').exists()).toBe(false)
    expect(part('count-report').exists()).toBe(true)
    wrapper!.unmount()

    await mountView({ ...REPORT, cycle: null, cycle_status: 'not_a_closing' })
    expect(part('report-tabs').exists()).toBe(false)
    expect(part('partial-notice').exists()).toBe(false)
    expect(part('cycle-cmv').exists()).toBe(false)
    expect(part('report-consumption').exists()).toBe(true)
  })

  it('shows the four blocks with the values of the API', async () => {
    // Case 08
    await mountView(REPORT)
    expect(text('summary-shortage')).toContain('−R$ 396,40')
    const shortages = wrapper!.findAll('[data-part="top-shortage"] [data-part="bar-row"]')
    expect(shortages.map((row) => row.get('[data-part="bar-name"]').text())).toEqual(['Filé mignon', 'Vodka Importada 1 L', 'Cerveja Long Neck 355 ml', 'Azeite extravirgem 500 ml'])
    expect(shortages[0]!.text()).toContain('−2,5 kg')
    expect(shortages[0]!.text()).toContain('−R$ 150,00')
    expect(text('differences-without-cost')).toBe('1 insumo com diferença está sem custo médio e não aparece aqui.')

    expect(text('recounted')).toBe('2 de 10 itens foram recontados.')
    expect(text('by-groups')).toContain('Bebidas do Salão')
    expect(text('by-groups')).toContain('3 de 4 itens com diferença')
    expect(text('many-groups')).toContain('No total da contagem, cada insumo entra uma vez só.')
    expect(text('by-categories')).toContain('Sem diferença: Descartáveis.')
    expect(text('by-categories')).toContain('1 de 1 item com diferença · 1 sem custo médio')

    const compared = wrapper!.findAll('[data-part="usage-compared"] [data-part="bar-row"]')
    expect(compared.map((row) => row.get('[data-part="bar-name"]').text())).toEqual(['Molho de Tomate Rústico', 'Tomate italiano'])
    expect(compared[0]!.text()).toContain('Não explicado: R$ 6,40')
    expect(text('losses-total')).toBe('Total R$ 54,50')

    expect(text('accuracy-change')).toBe('Esta contagem: 30%, 3,5 pontos acima da anterior (Estoque geral 15).')
    expect(wrapper!.findAll('[data-part="accuracy-column"]')).toHaveLength(2)
    // No person in the blocks: the return not found carries a name and stays out
    expect(text('count-report')).not.toContain('João Ferreira')
  })

  it('says it plainly when everything matched and there is nothing to compare', async () => {
    // Case 08
    await mountView({ ...REPORT, items: [] }, 'admin', false, '', (mocks) => {
      mocks.items.mockResolvedValue(COUNT_REPORT_ITEMS.map((item) => ({ ...item, difference: '0.000', estimated_value: '0.00', recount_count: 0 })))
      mocks.previous.mockResolvedValue([])
    })
    expect(text('all-matched')).toContain('Tudo bateu com o sistema')
    expect(text('recounted')).toBe('Nenhum item precisou ser recontado.')
    expect(part('no-estimate').exists()).toBe(true)
    expect(part('no-losses').exists()).toBe(true)
    expect(text('accuracy-first')).toContain('Não há contagem completa anterior para comparar.')
    expect(part('accuracy-column').exists()).toBe(false)
  })

  it('keeps five columns of the history on a phone', async () => {
    mockScreenWidth(390)
    await mountView(REPORT, 'admin', false, '', (mocks) => mocks.previous.mockResolvedValue([1, 5, 8, 12, 15, 19, 22].map((day) => ({ ...validatedCount(day, '70'), accuracy: '70' }))))
    const days = wrapper!.findAll('[data-part="accuracy-column"]').map((column) => column.findAll('span').at(-1)!.text())
    expect(days).toEqual(['12/11', '15/11', '19/11', '22/11', 'Esta'])
  })

  it('shows only the categories for a count without groups', async () => {
    await mountView(REPORT, 'admin', false, '', (mocks) => mocks.items.mockResolvedValue(COUNT_REPORT_ITEMS.map((item) => ({ ...item, groups: [] }))))
    expect(part('by-groups').exists()).toBe(false)
    expect(part('by-categories').exists()).toBe(true)
  })

  it('keeps the other blocks when one fails, and tries it again', async () => {
    // Case 09
    let history!: ReturnType<typeof mockCount>['previous']
    await mountView(REPORT, 'admin', false, '', (mocks) => {
      history = mocks.previous.mockRejectedValue(new Error('network'))
    })
    expect(wrapper!.findAll('[data-part="block-error"]')).toHaveLength(1)
    expect(part('top-shortage').exists()).toBe(true)
    history.mockResolvedValue([])
    await wrapper!.get('[data-part="report-accuracy"] [data-part="block-error"] button').trigger('click')
    await flushPromises()
    expect(part('block-error').exists()).toBe(false)
    expect(part('accuracy-first').exists()).toBe(true)
    wrapper!.unmount()

    // The report itself: only its block fails, and the tabs come back with it
    const getReport = await mountView(new Error('network'))
    expect(wrapper!.get('[data-part="report-usage"]').find('[data-part="block-error"]').exists()).toBe(true)
    expect(part('top-shortage').exists()).toBe(true)
    expect(part('report-tabs').exists()).toBe(false)
    getReport.mockResolvedValue(REPORT)
    await wrapper!.get('[data-part="report-usage"] [data-part="block-error"] button').trigger('click')
    await flushPromises()
    expect(part('report-tabs').exists()).toBe(true)
    expect(part('usage-compared').exists()).toBe(true)
  })

  it('reads nothing of the blocks for a reversed or a not validated count', async () => {
    // Case 10
    for (const code of ['COUNT_REVERSED', 'EXECUTION_STATUS_INVALID']) {
      let items!: ReturnType<typeof mockCount>['items']
      await mountView(new ApiError(409, code, 'x'), 'admin', false, '', (mocks) => {
        items = mocks.items
      })
      expect(part('count-report').exists()).toBe(false)
      expect(part('report-tabs').exists()).toBe(false)
      expect(items).not.toHaveBeenCalled()
      wrapper!.unmount()
    }
  })
})
