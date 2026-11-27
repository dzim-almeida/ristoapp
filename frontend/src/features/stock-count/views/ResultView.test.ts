import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { http } from '@/shared/api/client'
import { registerStockAdjustmentHost } from '@/shared/composables/useStockAdjustment'
import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME } from '../constants'
import { EVENTS, executionInProgress, executionItem, ITEM_LOTS, NOW, page, RESPONSIBLES, RESULT_ITEMS, RESULT_SUMMARY, SALES_STATUS } from '../fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-screen'
import { LATER_ROUTES, signIn } from '../test-utils'
import type { Execution, ResultItem, ResultSummary } from '../types'
import ResultView from './ResultView.vue'

const COMPLETED = executionInProgress({
  status: 'completed',
  submitted_at: '2026-11-24T12:15:00Z',
  validated_at: '2026-11-24T13:02:00Z',
  validated_by_name: 'Carlos André',
  progress: { total: 15, counted: 14, pending: 0, excluded: 1 },
})
const SENT = executionInProgress({ status: 'awaiting_validation', submitted_at: '2026-11-24T12:15:00Z' })
const READ_ITEMS = RESULT_ITEMS.map(({ estimated_value: _value, cost_missing: _cost, ...item }) => item as ResultItem)
const { shortage_value: _a, surplus_value: _b, net_value: _c, items_without_cost: _d, ...READ_SUMMARY } = RESULT_SUMMARY
const EXCLUDED = executionItem({
  id: '9e0f1a2b-3c4d-4e5f-8a6b-7c8d9e0f1a2b',
  status: 'excluded',
  item: { ...executionItem().item, name: 'Água com Gás 500 ml' },
  excluded: { reason: 'Garrafa quebrada, item descontinuado.', by: 'Carlos André', at: '2026-11-24T12:00:00Z' },
})
let wrapper: VueWrapper | undefined
let adjustmentHost: ReturnType<typeof registerStockAdjustmentHost> | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(NOW)
  vi.spyOn(stockCountService, 'listExcludedItems').mockResolvedValue([EXCLUDED])
  vi.spyOn(stockCountService, 'listExecutionEvents').mockResolvedValue(page(EVENTS))
  vi.spyOn(stockCountService, 'getSalesStatus').mockResolvedValue({ ...SALES_STATUS, posted_until: '2026-11-23' })
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
  // The movements host of App.vue (Stock-Count 14 §6.3)
  adjustmentHost = registerStockAdjustmentHost()
})

afterEach(() => {
  adjustmentHost?.unregister()
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(execution: Execution | Error, role: Role = 'admin', options: { items?: ResultItem[]; summary?: ResultSummary; query?: string } = {}) {
  signIn(role)
  const admin = role === 'admin'
  if (execution instanceof Error) vi.spyOn(stockCountService, 'getExecution').mockRejectedValue(execution)
  else vi.spyOn(stockCountService, 'getExecution').mockResolvedValue(execution)
  vi.spyOn(stockCountService, 'getResult').mockResolvedValue(page(options.items ?? (admin ? RESULT_ITEMS : READ_ITEMS), { total_items: 14 }))
  vi.spyOn(stockCountService, 'getResultSummary').mockResolvedValue(options.summary ?? (admin ? RESULT_SUMMARY : READ_SUMMARY))
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } },
      { path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } },
      { path: '/contagem/execucoes/:executionId/resultado', name: RESULT_ROUTE_NAME, component: ResultView },
      ...LATER_ROUTES.filter((record) => record.name !== RESULT_ROUTE_NAME),
    ],
  })
  await router.push(`/contagem/execucoes/${COMPLETED.id}/resultado${options.query ?? ''}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const headers = () => wrapper!.findAll('thead th').map((th) => th.text())

describe('ResultView', () => {
  it('shows the admin the completed result: values, causes as text, the shortcut, the excluded and the trail', async () => {
    // Stock-Count 12 · case 22
    await mountView(COMPLETED)

    expect(wrapper!.get('h1').text()).toBe('Bebidas e Bar · CT-0031')
    expect(wrapper!.get('[data-part="result-message"]').text()).toBe('Validada por Carlos André em 24/11 às 10:02. Esta contagem não muda mais.')
    expect(wrapper!.get('[data-part="started"]').text()).toBe('Hoje, 10:02')
    expect(wrapper!.get('[data-part="execution-card"]').text()).toContain('por Carlos André')
    expect(wrapper!.get('[data-part="summary-net"]').text()).toContain('−R$ 176,40')
    expect(headers()).toEqual(['Insumos / Grupo', 'Esperado', 'Físico', 'Diferença', 'Valor est.', 'Causa', 'Alertas', 'Ações'])
    expect(wrapper!.findAll('[data-part="cause"]')[0]!.text()).toBe('Não identificada')
    expect(wrapper!.findAll('[data-part="adjust-stock"]')).toHaveLength(4)
    expect(wrapper!.get('[data-part="excluded-item"]').text()).toContain('Água com Gás 500 ml')
    expect(wrapper!.findAll('[data-part="event"]')).toHaveLength(5)
    expect(wrapper!.text()).toContain('Contagem corretiva')
  })

  it('takes the admin of a submitted count to the review', async () => {
    // Stock-Count 12 · case 23
    await mountView(SENT)
    expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)
  })

  it('shows the stockist a submitted count without values nor causes', async () => {
    // Stock-Count 12 · case 24
    await mountView(SENT, 'stockist')

    expect(wrapper!.get('[data-part="values-notice"]').text()).toBe('Valores em R$ e custos aparecem só para o administrador.')
    expect(headers()).toEqual(['Insumos / Grupo', 'Esperado', 'Físico', 'Diferença', 'Alertas'])
    expect(wrapper!.get('[data-part="read-only-note"]').text()).toBe('Somente leitura. Dúvidas sobre algum item? Fale com o administrador.')
    expect(wrapper!.find('[data-part="adjust-stock"]').exists()).toBe(false)
  })

  it('shows the stockist a completed count with "Validada por..." and the shortcut', async () => {
    // Stock-Count 12 · case 25
    await mountView(COMPLETED, 'stockist')
    expect(wrapper!.get('[data-part="result-message"]').text()).toContain('Validada por Carlos André')
    expect(wrapper!.findAll('[data-part="adjust-stock"]').length).toBeGreaterThan(0)
  })

  it('never writes R$ for the stockist', async () => {
    // Stock-Count 12 · case 26
    await mountView(COMPLETED, 'stockist')
    const text = wrapper!.text().replace('Valores em R$ e custos aparecem só para o administrador.', '')
    expect(text).not.toContain('R$')
    expect(wrapper!.text()).not.toContain('sem custo')
  })

  it.each(['in_progress', 'cancelled'] as const)('has no result yet for a %s count without submission', async (status) => {
    // Stock-Count 12 · case 27
    await mountView(executionInProgress({ status, submitted_at: null }))
    expect(wrapper!.text()).toContain('Resultado ainda não disponível')
    await wrapper!.findAll('button').find((button) => button.text() === 'Voltar ao progresso')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
  })

  it('shows a corrected count with its notice and no correction button', async () => {
    // Stock-Count 12 · case 28
    await mountView({ ...COMPLETED, corrected_by: { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'CT-0032' } })
    expect(wrapper!.get('[data-part="corrected-notice"]').text()).toContain('Esta contagem foi corrigida por CT-0032.')
    expect(wrapper!.findAll('button').some((button) => button.text() === 'Contagem corretiva')).toBe(false)
  })

  it('shows the states of frame 25', async () => {
    // Stock-Count 12 · case 29
    await mountView(COMPLETED, 'admin', { summary: { ...RESULT_SUMMARY, items_with_difference: 0 } })
    expect(wrapper!.get('[data-part="no-divergence"]').text()).toContain('Acuracidade de 100%.')
    wrapper!.unmount()

    await mountView(COMPLETED, 'admin', { items: [], query: '?busca=xyz' })
    expect(wrapper!.text()).toContain('Nenhum item encontrado')
    wrapper!.unmount()

    await mountView(new Error('Network Error'))
    expect(wrapper!.text()).toContain('Não foi possível carregar o resultado')
    wrapper!.unmount()

    await mountView(new ApiError(404, 'EXECUTION_NOT_FOUND', 'x'))
    expect(wrapper!.text()).toContain('Contagem não encontrada')
  })

  it('reads the filters from the URL, with "sem-custo" only for the admin', async () => {
    // Stock-Count 12 · case 30
    await mountView(COMPLETED, 'admin', { query: '?divergencia=sem-custo&busca=vodka' })
    expect(vi.mocked(stockCountService.getResult).mock.lastCall![1]).toEqual({ search: 'vodka', groupId: null, divergence: 'no_cost', page: 1 })
    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por grupo')!.vm.$emit('update:modelValue', COMPLETED.groups[0]!.id)
    await flushPromises()
    expect(vi.mocked(stockCountService.getResult).mock.lastCall![1]).toMatchObject({ groupId: COMPLETED.groups[0]!.id, page: 1 })
    wrapper!.unmount()

    await mountView(COMPLETED, 'stockist', { query: '?divergencia=sem-custo' })
    expect(vi.mocked(stockCountService.getResult).mock.lastCall![1]).toMatchObject({ divergence: 'all' })
  })

  it('reads the lots of a semi-prepared row on demand', async () => {
    // Stock-Count 12 · case 31
    const lots = vi.spyOn(stockCountService, 'getItemLots').mockResolvedValue(ITEM_LOTS)
    await mountView(COMPLETED)
    expect(lots).not.toHaveBeenCalled()
    await wrapper!.get('[data-part="toggle-lots"]').trigger('click')
    await flushPromises()
    expect(wrapper!.get('[data-part="item-lots"]').text()).toContain('só leitura, sem comparação com o físico')
  })

  it('shows the expected and the physical of a completed blind count to both roles', async () => {
    // Stock-Count 12 · case 32
    await mountView({ ...COMPLETED, modality: 'blind' }, 'stockist')
    expect(wrapper!.findAll('[data-part="expected"]')[0]!.text()).toBe('48 un')
    expect(wrapper!.findAll('[data-part="physical"]')[0]!.text()).toBe('41 un')
  })

  it('keeps the result when the trail fails', async () => {
    // Stock-Count 12 · case 35
    vi.mocked(stockCountService.listExecutionEvents).mockRejectedValue(new Error('Network Error'))
    await mountView(COMPLETED)
    expect(wrapper!.findAll('tbody tr').length).toBeGreaterThan(0)
    expect(wrapper!.get('[data-part="timeline-error"]').text()).toContain('Não foi possível carregar o histórico.')
  })

  it('opens the movements panel filled on this screen when "Ajustar estoque" is clicked, without calling any API', async () => {
    // Stock-Count 12 · case 36; Stock-Count 14 · case 15: no change of route
    await mountView(COMPLETED)
    const before = router.currentRoute.value.fullPath
    const writes = [vi.spyOn(http, 'post'), vi.spyOn(http, 'patch'), vi.spyOn(http, 'put'), vi.spyOn(http, 'delete')]
    await wrapper!.findAll('[data-part="adjust-stock"]')[0]!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe(before)
    expect(adjustmentHost!.pending.value).toEqual({
      itemId: RESULT_ITEMS[0]!.item.id,
      direction: 'decrease',
      quantity: '7',
      reason: 'Contagem CT-0031',
    })
    // D2: the count never writes; the movements panel waits for the confirmation
    for (const write of writes) expect(write).not.toHaveBeenCalled()

    // Confirmed in the panel: the screen says so and stays, for the next adjustment
    adjustmentHost!.settle({ status: 'created' })
    await flushPromises()
    expect(wrapper!.get('[data-part="adjust-notice"]').text()).toBe(`Ajuste de ${RESULT_ITEMS[0]!.item.name} registrado.`)
    expect(router.currentRoute.value.fullPath).toBe(before)
    expect(wrapper!.findAll('[data-part="adjust-stock"]').length).toBeGreaterThan(1)
  })
})

describe('ResultView on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('shows cards with "Ajustar estoque", the note about it and the history folded', async () => {
    // Stock-Count 13 · case 24
    mockScreenWidth(390)
    await mountView(COMPLETED)

    expect(wrapper!.find('table').exists()).toBe(false)
    expect(wrapper!.findAll('[data-part="adjust-stock"]').every((link) => link.text() === 'Ajustar estoque')).toBe(true)
    expect(wrapper!.get('[data-part="adjust-note"]').text()).toBe('"Ajustar estoque" abre a Nova Movimentação aqui mesmo, já preenchida. A contagem nunca altera o saldo sozinha.')
    expect(wrapper!.get('#timeline-list').isVisible()).toBe(false)
    expect(wrapper!.findAll('button').some((button) => button.text() === 'Mostrar histórico')).toBe(true)
  })

  it('never writes R$ on the cards of the stockist', async () => {
    // Stock-Count 13 · case 23
    mockScreenWidth(390)
    await mountView(COMPLETED, 'stockist')

    expect(wrapper!.findAll('[data-part="card"]').length).toBeGreaterThan(0)
    expect(wrapper!.text().replace('Valores em R$ e custos aparecem só para o administrador.', '')).not.toContain('R$')
    expect(wrapper!.text()).not.toContain('Valor est.')
  })
})
