// ReviewView: the screen: header, cards, states, navigation, filters and the trail.
import { flushPromises } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/shared/api/errors'
import { BaseSelect } from '@/shared/components'

import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, RESULT_ROUTE_NAME } from '../constants'
import { ASSIGNED_EVENT, executionInProgress, executionWithCards, executionWithoutCards, page, PENDINGS, RESULT_ITEMS, RESULT_SUMMARY } from '../test-support/fixtures'
import { stockCountService } from '../service'
import {
  SENT,
  button,
  mountView,
  router,
  setupReviewView,
  validateButton,
  wrapper,
} from '../test-support/review-view-harness'

setupReviewView()

describe('ReviewView', () => {
  it('shows the header, the notices, the cards, the table and the excluded items', async () => {
    // Stock-Count 11 · case 28
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Câmara fria — sexta')
    expect(wrapper!.get('[data-part="code"]').text()).toBe('CT-0031')
    expect(wrapper!.text()).toContain('Aguardando validação')
    expect(wrapper!.get('[data-part="responsible"]').text()).toBe('Marcos Silva')
    // F2 (2026-12-04): sales are only analysis (decision 118): no notice to post them before validating
    expect(wrapper!.find('[data-part="sales-notice"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="summary-net"]').text()).toContain('−R$ 176,40')
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
    expect(wrapper!.get('[data-part="excluded-item"]').text()).toContain('Água com Gás 500 ml')
  })

  it('shows the bands, the cards of the header and the foot of the table, without the moved items', async () => {
    // Stock-Count 19 · cases 19 and 23
    vi.mocked(stockCountService.getPendings).mockResolvedValue(PENDINGS)
    await mountView()

    expect(wrapper!.get('[data-part="cut"]').text()).toBe('Ter 24/11 · 11:10')
    expect(wrapper!.get('[data-part="completeness"]').text()).toBe('Completa')
    expect(wrapper!.get('[data-part="composition"]').text()).toBe('14 insumos · 2 etiquetas')
    expect(wrapper!.get('[data-part="origin"]').text()).toBe('Contagem avulsa')
    expect(wrapper!.get('[data-part="pendings-banner"]').text()).toContain('3 pendências')
    expect(wrapper!.get('[data-part="warnings-banner"]').text()).toContain('4 avisos')
    // Stock-Count 32 §10.2: the foot counts the labels not found of the pendings (F01n-3); PENDINGS has none
    expect(wrapper!.get('[data-part="labels-missing"]').text()).toContain('0 etiquetas não encontradas')
    expect(wrapper!.get('[data-part="without-difference"]').text()).toContain('11 de 14 insumos sem diferença')

    const alerts = wrapper!.findAll('[data-part="item-alerts"]').map((node) => node.text())
    expect(alerts[0]).toBe('Recontagem pendente')
    expect(alerts[1]).toBe('Sobra acima da tolerância')
    expect(alerts[4]).toBe('Etiqueta usada achadaSem custo')
    // The purchase received before the cut entered the expected (aviso purchase_after_marker)
    expect(wrapper!.findAll('[data-part="expected"]')[1]!.text()).toBe('35 + entrada 10 un')

    expect(wrapper!.text()).not.toMatch(/movimentad/i)
    expect(wrapper!.find('[data-part="moved-notice"]').exists()).toBe(false)
  })

  it.each([
    ['in_progress', EXECUTION_ROUTE_NAME],
    ['completed', RESULT_ROUTE_NAME],
    ['cancelled', EXECUTION_ROUTE_NAME],
  ] as const)('takes a %s count to its screen', async (status, target) => {
    // Stock-Count 11 · case 31
    await mountView(executionInProgress({ status }))
    expect(router.currentRoute.value.name).toBe(target)
  })

  it('takes the stockist to the overview', async () => {
    // Stock-Count 11 · case 32
    await mountView(SENT, 'stockist')
    expect(router.currentRoute.value.name).toBe(OVERVIEW_ROUTE_NAME)
    // Stock-Count 19 · case 22: the pendings are of the admin
    expect(stockCountService.getPendings).not.toHaveBeenCalled()
  })

  it('shows the states of frame 25', async () => {
    // Stock-Count 11 · case 33
    vi.mocked(stockCountService.getResult).mockRejectedValueOnce(new ApiError(409, 'RESULT_NOT_AVAILABLE', 'x'))
    await mountView()
    expect(wrapper!.text()).toContain('Resultado ainda não disponível')
    expect(wrapper!.text()).toContain('O resultado só aparece depois que a contagem é finalizada.')
    expect(button('Voltar ao progresso')).toBeDefined()
    wrapper!.unmount()

    vi.mocked(stockCountService.getResultSummary).mockResolvedValueOnce({ ...RESULT_SUMMARY, items_with_difference: 0 })
    await mountView()
    expect(wrapper!.get('[data-part="no-divergence"]').text()).toContain('Todos os 14 itens conferidos bateram com o saldo de referência. Acuracidade de 100%.')
    wrapper!.unmount()

    vi.mocked(stockCountService.getResult).mockResolvedValue(page([]))
    await mountView(SENT, 'admin', '?busca=xyz')
    expect(wrapper!.text()).toContain('Nenhum item encontrado')
    expect(button('Limpar filtros')).toBeDefined()
    wrapper!.unmount()

    vi.mocked(stockCountService.getResultSummary).mockResolvedValueOnce({ ...RESULT_SUMMARY, items_counted: 0, items_excluded: 15 })
    await mountView()
    expect(wrapper!.get('[data-part="all-excluded"]').text()).toContain('Todos os itens foram excluídos. Cancele a contagem; ela não pode ser validada.')
    expect(validateButton().attributes()).toHaveProperty('disabled')
    wrapper!.unmount()

    await mountView(new Error('Network Error'))
    expect(wrapper!.text()).toContain('Não foi possível carregar o resultado')
    wrapper!.unmount()

    await mountView(new ApiError(404, 'EXECUTION_NOT_FOUND', 'x'))
    expect(wrapper!.text()).toContain('Contagem não encontrada')
  })

  it('shows the cards above the table and filters by the one clicked (Stock-Count 58 · case 19)', async () => {
    const counted = executionWithCards()
    await mountView(counted)
    const [dry, drinks] = counted.groups

    expect(wrapper!.get('[data-part="cards-summary"] h2').text()).toBe('Cartões')
    const rows = wrapper!.findAll('[data-part="summary-card"]')
    expect(rows).toHaveLength(3)
    expect(rows[1]!.text()).toContain('Responsável: Davi Santos')
    // The admin sent it in the place of the responsible
    expect(rows[1]!.text()).toContain('Enviado por Carla Lima às 09:15')
    expect(wrapper!.findAllComponents(BaseSelect).some((select) => select.props('label') === 'Filtrar por cartão')).toBe(true)

    await rows[1]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ grupo: drinks!.id })
    expect(vi.mocked(stockCountService.getResult).mock.lastCall![1]).toMatchObject({ groupId: drinks!.id, page: 1 })
    expect(wrapper!.findAll('[data-part="summary-card"]')[1]!.attributes('aria-pressed')).toBe('true')
    expect(wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por cartão')!.props('modelValue')).toBe(drinks!.id)

    // The select and the block share the filter
    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por cartão')!.vm.$emit('update:modelValue', dry!.id)
    await flushPromises()
    expect(wrapper!.findAll('[data-part="summary-card"]')[0]!.attributes('aria-pressed')).toBe('true')
    await wrapper!.findAll('[data-part="summary-card"]')[0]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('keeps the old count without cards as it was: no block, the filter by group (Stock-Count 58 · decision 201)', async () => {
    await mountView(executionWithoutCards())
    expect(wrapper!.find('[data-part="cards-summary"]').exists()).toBe(false)
    expect(wrapper!.findAllComponents(BaseSelect).some((select) => select.props('label') === 'Filtrar por grupo')).toBe(true)
  })

  it('names the finalization as the cut and the responsible of the count in the header (Stock-Count 58 · cases 16 and 17)', async () => {
    vi.mocked(stockCountService.getPendings).mockResolvedValue(PENDINGS)
    await mountView(executionWithCards())
    const text = wrapper!.get('[data-part="review-cards"]').text()
    expect(text).toContain('Responsável da contagem')
    expect(text).toContain('finalização')
    expect(text).not.toContain('primeiro envio')
  })

  it('writes the filters in the URL and asks the API on page 1', async () => {
    // Stock-Count 11 · case 34
    await mountView(SENT, 'admin', '?pagina=2')
    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por divergência')!.vm.$emit('update:modelValue', 'shortage')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ divergencia: 'faltas' })
    expect(vi.mocked(stockCountService.getResult).mock.lastCall![1]).toEqual({ search: '', groupId: null, divergence: 'shortage', page: 1 })

    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por cartão')!.vm.$emit('update:modelValue', SENT.groups[1]!.id)
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ divergencia: 'faltas', grupo: SENT.groups[1]!.id })
  })
  it('shows the expected and the value of a blind count to the admin, with only the calls of the contract', async () => {
    // Stock-Count 11 · case 38
    const itemReads = vi.spyOn(stockCountService, 'getExecutionItem')
    const itemLists = vi.spyOn(stockCountService, 'listExecutionItems')
    await mountView(executionInProgress({ ...SENT, modality: 'blind' }))
    expect(wrapper!.findAll('[data-part="expected"]')[0]!.text()).toBe('48 un')
    expect(wrapper!.findAll('[data-part="value"]')[0]!.text()).toBe('−R$ 87,50')
    // The excluded block is mocked above (listExcludedItems): no other item read
    expect(itemReads).not.toHaveBeenCalled()
    expect(itemLists).not.toHaveBeenCalled()
  })

  it('counts only the counted items in the footer', async () => {
    // Stock-Count 11 · case 43
    vi.mocked(stockCountService.getResult).mockResolvedValue(page(RESULT_ITEMS, { total_items: 14, total_pages: 3 }))
    await mountView()
    expect(wrapper!.text()).toMatch(/Exibindo\s*1\s*a\s*5\s*de\s*14\s*itens/)
  })

  it('shows the trail with the change of responsible (Stock-Count 14 · case 9)', async () => {
    vi.mocked(stockCountService.listExecutionEvents).mockResolvedValue(page([ASSIGNED_EVENT]))
    await mountView(SENT)

    const trail = wrapper!.get('[aria-labelledby="timeline-title"]')
    expect(trail.text()).toContain('Histórico da contagem')
    expect(trail.get('[data-part="event-title"]').text()).toBe('Responsável alterado')
    expect(trail.get('[data-part="event-detail"]').text()).toBe('De Marcos Silva para Davi Santos.')
    expect(trail.text()).toContain('Carlos André')
  })
})
