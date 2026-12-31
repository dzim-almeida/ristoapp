import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME } from '../constants'
import { EVENTS, executionInProgress, executionItem, executionWithCards, executionWithoutCards, ITEM_LABELS, ITEM_LOTS, NOW, page, RESPONSIBLES, RESULT_ITEMS, RESULT_SUMMARY, SALES_DAY, SEMI_ITEM } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
import { LATER_ROUTES, signIn } from '../test-support/test-utils'
import type { Execution, ExecutionEvent, ResultItem, ResultSummary } from '../types'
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
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
  vi.spyOn(stockCountService, 'listAllExecutionItems').mockResolvedValue([executionItem(), SEMI_ITEM])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(execution: Execution | Error, role: Role = 'admin', options: { items?: ResultItem[]; summary?: ResultSummary; query?: string; state?: Record<string, string> } = {}) {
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
  const url = `/contagem/execucoes/${COMPLETED.id}/resultado${options.query ?? ''}`
  await router.push(options.state ? { path: url, state: options.state } : url)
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
const menuItems = () => [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].map((node) => node.textContent?.trim())
const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const dialogButton = (text: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!
async function chooseMenu(selector: string, item: string) {
  await wrapper!.get(selector).trigger('keydown', { key: 'Enter' })
  await flushPromises()
  ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === item)!.click()
  await flushPromises()
}
async function fill(reason: string, password: string) {
  const textarea = dialog().querySelector<HTMLTextAreaElement>('textarea')!
  textarea.value = reason
  textarea.dispatchEvent(new Event('input'))
  const input = dialog().querySelector<HTMLInputElement>('input[type="password"]')!
  input.value = password
  input.dispatchEvent(new Event('input'))
  await flushPromises()
}
const VALIDATED: ExecutionEvent = { ...EVENTS[0]!, id: '7a7a7a7a-7a7a-4a7a-8a7a-7a7a7a7a7a7a', event_type: 'validated', reason: null, item: null, details: { items: 14, lines: 18, completeness: 'complete' } }
const REVERSED: ExecutionEvent = { ...VALIDATED, id: '8b8b8b8b-8b8b-4b8b-8b8b-8b8b8b8b8b8b', event_type: 'reversed', reason: 'Validada com a compra errada.', details: { items: 14, lines: 18 } }
const REVERSED_COUNT = { ...COMPLETED, reversed_at: '2026-11-25T12:00:00Z', reversed_by_name: 'Carlos André', reversal_reason: 'Validada com a compra errada.' }

describe('ResultView', () => {
  it('shows the admin the completed result: values, the shortcut, the excluded and the trail, with no cause', async () => {
    // Stock-Count 12 · case 22
    await mountView(COMPLETED)

    expect(wrapper!.get('h1').text()).toBe('Câmara fria — sexta')
    expect(wrapper!.get('[data-part="code"]').text()).toBe('CT-0031')
    // Stock-Count 20 · case 7: the validation wrote off the stock
    expect(wrapper!.get('[data-part="result-message"]').text()).toBe('Validada por Carlos André em 24/11 às 10:02. O estoque foi baixado.')
    expect(wrapper!.get('[data-part="responsible"]').text()).toBe('Marcos Silva')
    expect(wrapper!.get('[data-part="summary-net"]').text()).toContain('−R$ 176,40')
    // Stock-Count 32 D7 and D8: no cause column, "Estoque atual"
    expect(headers()).toEqual(['Insumos / Grupo', 'Estoque atual', 'Físico', 'Diferença', 'Valor est.', 'Alertas', 'Ações'])
    expect(wrapper!.findAll('[data-part="cause"]')).toHaveLength(0)
    expect(wrapper!.find('[data-part="adjust-stock"]').exists()).toBe(false)
    // F2 (2026-12-04): no "Nenhuma venda foi lançada ainda" notice, even without sales
    expect(wrapper!.find('[data-part="sales-notice"]').exists()).toBe(false)
    expect(wrapper!.findAll('[data-part="item-menu"]')).toHaveLength(RESULT_ITEMS.length)
    expect(wrapper!.get('[data-part="labels-missing"]').text()).toContain('3 etiquetas sem leitura')
    expect(wrapper!.get('[data-part="excluded-item"]').text()).toContain('Água com Gás 500 ml')
    expect(wrapper!.findAll('[data-part="event"]')).toHaveLength(5)
    await wrapper!.get('[data-part="execution-menu"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(menuItems()).toEqual(['Contagem corretiva', 'Estornar contagem'])
  })

  it('takes the admin of a submitted count to the review', async () => {
    // Stock-Count 12 · case 23
    await mountView(SENT)
    expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)
  })

  it('shows the stockist a submitted count without values nor causes', async () => {
    // Stock-Count 12 · case 24
    await mountView(SENT, 'stockist')

    expect(wrapper!.get('[data-part="values-notice"]').text()).toBe('Só o administrador confere e valida. Você vê o resultado em modo de leitura.')
    expect(headers()).toEqual(['Insumos / Grupo', 'Estoque atual', 'Físico', 'Diferença', 'Alertas'])
    expect(wrapper!.get('[data-part="read-only-note"]').text()).toBe('Somente leitura. Dúvidas sobre algum item? Fale com o administrador.')
    expect(wrapper!.find('[data-part="item-menu"]').exists()).toBe(false)
  })

  it('shows the stockist a completed count in reading mode, without R$ and without menus', async () => {
    // Stock-Count 12 · case 25, Stock-Count 20 · case 11
    await mountView(COMPLETED, 'stockist')
    expect(wrapper!.get('[data-part="result-message"]').text()).toContain('Validada por Carlos André')
    expect(wrapper!.find('[data-part="execution-menu"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="item-menu"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('R$')
  })

  it('shows the cards of a validated count, kept as history even when reversed (Stock-Count 58 · decision 197)', async () => {
    const validated = executionWithCards({ status: 'completed', validated_at: '2026-11-24T13:02:00Z', validated_by_name: 'Carlos André' })
    await mountView(validated)
    expect(wrapper!.findAll('[data-part="summary-card"]')).toHaveLength(3)
    expect(wrapper!.text()).toContain('Enviado por Carla Lima')
    wrapper!.unmount()

    await mountView({ ...validated, reversed_at: '2026-11-25T12:00:00Z', reversed_by_name: 'Carla Lima', reversal_reason: 'Validada com a compra errada.' })
    expect(wrapper!.findAll('[data-part="summary-card"]')).toHaveLength(3)
  })

  it('has no block of cards in an old count without responsibles, and filters by group (Stock-Count 58 · case 20)', async () => {
    await mountView(executionWithoutCards({ status: 'completed', validated_at: '2026-11-24T13:02:00Z', validated_by_name: 'Carlos André' }))
    expect(wrapper!.find('[data-part="cards-summary"]').exists()).toBe(false)
    expect(wrapper!.findAllComponents(BaseSelect).some((select) => select.props('label') === 'Filtrar por grupo')).toBe(true)
  })

  it('never writes R$ for the stockist', async () => {
    // Stock-Count 12 · case 26
    await mountView(COMPLETED, 'stockist')
    expect(wrapper!.text()).not.toContain('R$')
    expect(wrapper!.text()).not.toContain('sem custo')
  })

  it.each(['in_progress', 'cancelled'] as const)('has no result yet for a %s count without submission', async (status) => {
    // Stock-Count 12 · case 27
    await mountView(executionInProgress({ status, submitted_at: null }))
    expect(wrapper!.text()).toContain('Resultado ainda não disponível')
    // Stock-Count 58 · case 21
    expect(wrapper!.text()).toContain('O resultado só aparece depois que a contagem é finalizada. Os responsáveis enviam os cartões e o administrador finaliza a contagem.')
    await wrapper!.findAll('button').find((button) => button.text() === 'Voltar ao progresso')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
  })

  it('shows a corrected count with its notice and no correction button', async () => {
    // Stock-Count 12 · case 28
    await mountView({ ...COMPLETED, corrected_by: { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'CT-0032' } })
    expect(wrapper!.get('[data-part="corrected-notice"]').text()).toContain('Esta contagem foi corrigida por CT-0032.')
    await wrapper!.get('[data-part="execution-menu"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(menuItems()).toEqual(['Estornar contagem'])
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
    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por cartão')!.vm.$emit('update:modelValue', COMPLETED.groups[0]!.id)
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

  it('reverses with the password and the justification, and says how many lines were undone', async () => {
    // Stock-Count 20 · case 8
    vi.mocked(stockCountService.listExecutionEvents).mockResolvedValue(page([VALIDATED, ...EVENTS]))
    const reverse = vi.spyOn(stockCountService, 'reverseExecution').mockResolvedValue(REVERSED_COUNT)
    await mountView(COMPLETED)
    await chooseMenu('[data-part="execution-menu"]', 'Estornar contagem')
    expect(dialog().textContent).toContain('Estornar a contagem CT-0031?')
    expect(dialog().querySelector('[data-part="reversal-warning"]')!.textContent).toContain('18 linhas são estornadas.')

    vi.mocked(stockCountService.getExecution).mockResolvedValue(REVERSED_COUNT)
    vi.mocked(stockCountService.listExecutionEvents).mockResolvedValue(page([REVERSED, VALIDATED, ...EVENTS]))
    await fill('  Validada com a compra errada.  ', 'segredo 1')
    dialogButton('Estornar contagem').click()
    await flushPromises()
    expect(reverse).toHaveBeenCalledWith(COMPLETED.id, { reason: 'Validada com a compra errada.', password: 'segredo 1' })
    // F11 (2026-12-04): the red band already says "Contagem estornada"; the success tells only the lines
    expect(wrapper!.get('[data-part="reversed-success"]').text()).toBe('18 linhas do estoque desfeitas.')
    expect(wrapper!.get('[data-part="reversed-success"]').text()).not.toContain('Contagem estornada')
  })

  it('shows "Senha incorreta." in the field and the refusals of F09', async () => {
    // Stock-Count 20 §7
    vi.spyOn(stockCountService, 'reverseExecution')
      .mockRejectedValueOnce(new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }))
      .mockRejectedValueOnce(new ApiError(409, 'COUNT_SUPERSEDED', 'x', undefined, [{ field: 'items', message: 'Cerveja Long Neck 355 ml' }]))
    await mountView(COMPLETED)
    await chooseMenu('[data-part="execution-menu"]', 'Estornar contagem')
    await fill('Validada com a compra errada.', 'errada')
    dialogButton('Estornar contagem').click()
    await flushPromises()
    expect(dialog().textContent).toContain('Senha incorreta.')
    expect(dialog().querySelector<HTMLInputElement>('input[type="password"]')!.value).toBe('')

    await fill('Validada com a compra errada.', 'segredo 1')
    dialogButton('Estornar contagem').click()
    await flushPromises()
    expect(dialog().textContent).toContain('Não é possível estornar')
    expect(dialog().querySelector('[data-part="refusal-title"]')!.textContent).toBe('Há uma contagem posterior destes insumos')
    expect(dialog().querySelector('[data-part="refusal-line"]')!.textContent).toContain('Cerveja Long Neck 355 ml')
    dialogButton('Entendi').click()
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it('asks to print the new label of each lot whose pot waits for its print, once per lot', async () => {
    // Stock-Count 32 §10.4, Revisão 14
    const pot = (n: number, lotCode: string, details: Record<string, unknown>): ExecutionEvent => ({
      ...VALIDATED,
      id: `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`,
      event_type: 'pot_accepted',
      item: null,
      reason: 'Peso acima do saldo.',
      details: { lot_code: lotCode, label: 'Pote 1', ...details },
    })
    vi.mocked(stockCountService.listExecutionEvents).mockResolvedValue(
      page([
        pot(1, 'LT-0412', { reissue_label: true, label_pending: true }),
        pot(2, 'LT-0412', { reissue_label: true, label_pending: true }),
        pot(3, 'LT-0413', { reissue_label: true, label_pending: false }),
        pot(4, 'LT-0414', { reissue_label: false, label_pending: true }),
        VALIDATED,
        ...EVENTS,
      ]),
    )
    await mountView(COMPLETED)
    expect(wrapper!.findAll('[data-part="label-reprint"]').map((alert) => alert.text())).toEqual(['Imprima a nova etiqueta do lote LT-0412'])
  })

  it('says the count was already reversed and reads it again', async () => {
    // Stock-Count 20 · case 9
    vi.spyOn(stockCountService, 'reverseExecution').mockRejectedValue(new ApiError(409, 'COUNT_ALREADY_REVERSED', 'Esta contagem já foi estornada.'))
    await mountView(COMPLETED)
    const reads = vi.mocked(stockCountService.getExecution).mock.calls.length
    await chooseMenu('[data-part="execution-menu"]', 'Estornar contagem')
    await fill('Validada com a compra errada.', 'segredo 1')
    dialogButton('Estornar contagem').click()
    await flushPromises()
    expect(dialog().querySelector('[data-part="reversal-error"]')!.textContent).toContain('Esta contagem já foi estornada.')
    expect(vi.mocked(stockCountService.getExecution).mock.calls.length).toBeGreaterThan(reads)
  })

  it('shows a reversed count with its badge, its band and the trail, without reversing again', async () => {
    // Stock-Count 20 · cases 10 and 12
    vi.mocked(stockCountService.listExecutionEvents).mockResolvedValue(page([REVERSED, VALIDATED]))
    await mountView(REVERSED_COUNT)
    expect(wrapper!.get('[data-part="reversed"]').text()).toBe('Estornada')
    expect(wrapper!.get('[data-part="result-message"]').text()).toBe('Estornada por Carlos André em 25/11 às 09:00.')
    expect(wrapper!.get('[data-part="reversed-notice"]').text()).toContain('Contagem estornada: "Validada com a compra errada."')
    expect(wrapper!.get('[data-part="reversed-notice"]').text()).toContain('Esta contagem não é mais corte de CMV.')
    expect(wrapper!.find('[data-part="execution-menu"]').exists()).toBe(false)
    expect(wrapper!.findAll('button').some((button) => button.text() === 'Contagem corretiva')).toBe(true)

    const titles = wrapper!.findAll('[data-part="event-title"]').map((node) => node.text())
    const details = wrapper!.findAll('[data-part="event-detail"]').map((node) => node.text())
    expect(titles).toEqual(['Contagem estornada', 'Contagem validada'])
    expect(details).toEqual(['"Validada com a compra errada.". 18 linhas desfeitas.', 'Atestado: todas as compras da janela estão lançadas. 18 linhas gravadas.'])
  })

  it('opens the rounds, the movements and the labels of an item from its menu', async () => {
    // Stock-Count 20 §9.5 (F13)
    const labels = vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue(ITEM_LABELS)
    await mountView(COMPLETED)
    await wrapper!.findAll('[data-part="item-menu"]')[4]!.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(menuItems()).toEqual(['Ver rodadas', 'Ver movimentações', 'Ver etiquetas'])
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === 'Ver etiquetas')!.click()
    await flushPromises()
    expect(labels).toHaveBeenCalledWith(COMPLETED.id, RESULT_ITEMS[4]!.id)
    expect(document.querySelectorAll('[data-part="item-label"]')).toHaveLength(ITEM_LABELS.length)
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()

    await chooseMenu('[data-part="item-menu"]', 'Ver movimentações')
    expect(router.currentRoute.value.name).toBe('movimentacoes')
    expect(router.currentRoute.value.query).toEqual({ busca: 'Cerveja Long Neck 355 ml' })
  })
})

describe('ResultView · the closing and its late count (Stock-Count 32 §10.4)', () => {
  const CLOSING = { ...COMPLETED, kind: 'closing' as const, closing_missing_items: 2 }
  const LATE = executionInProgress({ id: '7d8e9f0a-1b2c-4d3e-8f4a-5b6c7d8e9f0a', kind: 'late', code: 'CT-0037', closing: { id: COMPLETED.id, code: COMPLETED.code } })
  const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)
  // The late count needs a name (Stock-Count 55 §8.8)
  const typeName = async (text: string) => {
    const input = dialog().querySelector<HTMLInputElement>('input[placeholder^="Ex.: Câmara"]')!
    input.value = text
    input.dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
  }

  it('says "Faltam 2 insumos sem medição" and creates the late count from "Contar os que faltaram" (case 08)', async () => {
    vi.spyOn(stockCountService, 'createLateCount').mockResolvedValue(LATE)
    await mountView(CLOSING)
    expect(wrapper!.get('[data-part="closing-status"]').text()).toContain('Faltam 2 insumos sem medição')
    button('Contar os que faltaram')!.trigger('click')
    await flushPromises()
    await typeName('Tardia — sexta')
    dialogButton('Criar contagem tardia').click()
    await flushPromises()
    expect(stockCountService.createLateCount).toHaveBeenCalledWith(COMPLETED.id, { name: 'Tardia — sexta', responsible_id: '99999999-9999-4999-8999-999999999999', modality: 'blind', start: false })
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
  })

  it('says "Fechamento completo" and offers no late count when the closing left nothing unmeasured', async () => {
    await mountView({ ...CLOSING, closing_missing_items: 0 })
    expect(wrapper!.get('[data-part="closing-status"]').text()).toContain('Fechamento completo')
    expect(button('Contar os que faltaram')).toBeUndefined()
  })

  it('shows the missing count to the stockist with no late count button', async () => {
    await mountView(CLOSING, 'stockist')
    expect(wrapper!.get('[data-part="closing-status"]').text()).toContain('Faltam 2 insumos sem medição')
    expect(button('Contar os que faltaram')).toBeUndefined()
  })

  it('keeps the dialog open and shows the names the server refuses (§11)', async () => {
    vi.spyOn(stockCountService, 'createLateCount').mockRejectedValue(
      new ApiError(409, 'LATE_ITEM_COUNTED_AFTER', 'Estes insumos já foram contados depois do fechamento. A contagem tardia não vale para eles.', {}, [
        { field: 'items', message: 'Sal grosso' },
      ]),
    )
    await mountView(CLOSING)
    button('Contar os que faltaram')!.trigger('click')
    await flushPromises()
    await typeName('Tardia')
    dialogButton('Criar contagem tardia').click()
    await flushPromises()
    expect(dialog().textContent).toContain('Sal grosso')
    expect(router.currentRoute.value.name).not.toBe(EXECUTION_ROUTE_NAME)
  })
})

describe('ResultView on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('shows cards with the menu of the item and the history folded', async () => {
    // Stock-Count 13 · case 24; Stock-Count 20: the menu of the item instead of "Ajustar estoque"
    mockScreenWidth(390)
    await mountView(COMPLETED)

    expect(wrapper!.find('table').exists()).toBe(false)
    expect(wrapper!.findAll('[data-part="result-card"] [data-part="item-menu"]')).toHaveLength(RESULT_ITEMS.length)
    expect(wrapper!.find('[data-part="adjust-stock"]').exists()).toBe(false)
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

describe('ResultView, the day of sales (Stock-Count 61 · case 12)', () => {
  const CLOSING = { ...COMPLETED, sales_day: SALES_DAY }
  const card = () => wrapper!.find('[data-part="sales-day-card"]')
  const dialog = () => document.querySelector('[role="dialog"]')

  it('shows the card of a closing to the admin only, and nothing without the day', async () => {
    await mountView(CLOSING)
    expect(card().exists()).toBe(true)
    expect(dialog()).toBeNull()
    wrapper!.unmount()
    await mountView(CLOSING, 'stockist')
    expect(card().exists()).toBe(false)
    wrapper!.unmount()
    await mountView(COMPLETED)
    expect(card().exists()).toBe(false)
  })

  it('saves the day from the dialog, with the notice', async () => {
    const save = vi.spyOn(stockCountService, 'setSalesDay').mockResolvedValue(CLOSING)
    await mountView(CLOSING)
    await card().get('button').trigger('click')
    await flushPromises()
    ;[...dialog()!.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Salvar')!.click()
    await flushPromises()
    expect(save).toHaveBeenCalledWith(COMPLETED.id, '2026-11-23')
    expect(dialog()).toBeNull()
    expect(wrapper!.text()).toContain('Dia de vendas salvo.')
  })

  it('opens the dialog when a reason of the CMV % leads here', async () => {
    await mountView(CLOSING, 'admin', { state: { action: 'sales-day' } })
    expect(dialog()!.textContent).toContain('Confirmar o dia de vendas')
  })
})
