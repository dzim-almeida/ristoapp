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
import { ASSIGNED_EVENT, executionInProgress, executionItem, NOW, page, PENDINGS, POT_LABEL, RESPONSIBLES, RESULT_ITEMS, RESULT_SUMMARY, SEMI_ITEM } from '../test-support/fixtures'
import { requireAdmin } from '../route'
import { stockCountService } from '../service'
import { LATER_ROUTES, signIn } from '../test-support/test-utils'
import type { Execution, Pending, Pendings } from '../types'
import ReviewView from './ReviewView.vue'

const SENT = executionInProgress({ status: 'awaiting_validation', submitted_at: '2026-11-24T12:15:00Z', progress: { total: 15, counted: 14, pending: 0, excluded: 1 } })
const [RECOUNT, SURPLUS, LABEL] = PENDINGS.required as [Pending, Pending, Pending]
/** The pot of POT_LABEL weighed 1,25 kg over a balance of 1 kg (decision 153). */
const POT: Pending = {
  kind: 'pot_irregular',
  item: { id: RESULT_ITEMS[4]!.id, name: RESULT_ITEMS[4]!.item.name },
  label: { portion_id: POT_LABEL.portion_id, lot_code: POT_LABEL.lot_code, label: POT_LABEL.label, label_code: POT_LABEL.label_code },
  quantity: '0.250',
  tolerance: '0.050',
  reason: null,
  exit: null,
  use_id: null,
}
/** No pending and no warning: the review of the old cases. */
const CLEAR: Pendings = { ...PENDINGS, required: [], warnings: [] }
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
  vi.spyOn(stockCountService, 'getResult').mockResolvedValue(page(RESULT_ITEMS, { total_items: 14 }))
  vi.spyOn(stockCountService, 'getResultSummary').mockResolvedValue(RESULT_SUMMARY)
  vi.spyOn(stockCountService, 'listExcludedItems').mockResolvedValue([EXCLUDED])
  vi.spyOn(stockCountService, 'listAllResultItems').mockImplementation(async (_id, divergence) =>
    divergence === 'all' ? RESULT_ITEMS : RESULT_ITEMS.filter((item) => (divergence === 'shortage' ? item.difference.startsWith('-') : !item.difference.startsWith('-') && Number(item.difference) > 0)),
  )
  vi.spyOn(stockCountService, 'getPendings').mockResolvedValue(CLEAR)
  vi.spyOn(stockCountService, 'listAllExecutionItems').mockResolvedValue([executionItem(), SEMI_ITEM])
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
  vi.spyOn(stockCountService, 'listExecutionEvents').mockResolvedValue(page([]))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(execution: Execution | Error = SENT, role: Role = 'admin', query = '') {
  signIn(role)
  if (execution instanceof Error) vi.spyOn(stockCountService, 'getExecution').mockRejectedValue(execution)
  else vi.spyOn(stockCountService, 'getExecution').mockResolvedValue(execution)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/execucoes/:executionId/conferencia', name: REVIEW_ROUTE_NAME, component: ReviewView, beforeEnter: requireAdmin },
      ...LATER_ROUTES.filter((record) => record.name !== REVIEW_ROUTE_NAME),
    ],
  })
  await router.push(`/contagem/execucoes/${SENT.id}/conferencia${query}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)
const dialogButton = (text: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === text)!
const validateButton = () => button('Validar e baixar')!
async function openPendings() {
  await wrapper!.get('[data-part="pendings-banner"]').findAll('button').find((node) => node.text() === 'Ver detalhes')!.trigger('click')
  await flushPromises()
}
const pendingCard = (kind: Pending['kind']) => document.querySelector<HTMLElement>(`[data-part="pending"][data-kind="${kind}"]`)!
const buttonIn = (root: ParentNode, text: string) => [...root.querySelectorAll<HTMLButtonElement>('button')].filter((node) => node.textContent?.trim() === text)
/** Resolves the surplus and the label of PENDINGS on the screen, through the drawer and the dialogs. */
/** Stock-Count 32 D3 and §10.3: the surplus is entered on its card, and the used label is justified (F04n). */
async function resolveSurplusAndLabel() {
  await openPendings()
  const surplus = pendingCard('surplus_above_tolerance')
  await reveal(surplus)
  ;[...surplus.querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.includes('Entrada na sobra'))!.click()
  await flushPromises()
  const reason = surplus.querySelector<HTMLTextAreaElement>('textarea')!
  reason.value = 'Sobra conferida na câmara fria.'
  reason.dispatchEvent(new Event('input'))
  await flushPromises()
  buttonIn(surplus, 'Confirmar')[0]!.click()
  await flushPromises()
  await reveal(pendingCard('used_label_found'))
  buttonIn(pendingCard('used_label_found'), 'Justificar')[0]!.click()
  await flushPromises()
  const justify = document.querySelector<HTMLTextAreaElement>('[role="dialog"] textarea')!
  justify.value = 'A porção continua usada na cozinha.'
  justify.dispatchEvent(new Event('input'))
  await flushPromises()
  // The dialog opens over the drawer, so its button is the last one with that text
  ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].filter((node) => node.textContent?.trim() === 'Justificar').at(-1)!.click()
  await flushPromises()
}
/** Stock-Count 32 §16 · case 06: "Estornar leitura" on the used label, the justification in the dialog, no password there. */
async function reverseLabel() {
  await openPendings()
  await reveal(pendingCard('used_label_found'))
  buttonIn(pendingCard('used_label_found'), 'Estornar leitura')[0]!.click()
  await flushPromises()
  const reason = document.querySelector<HTMLTextAreaElement>('[role="dialog"] textarea')!
  reason.value = 'Porção achada na geladeira: a leitura foi feita por engano.'
  reason.dispatchEvent(new Event('input'))
  await flushPromises()
  ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].filter((node) => node.textContent?.trim() === 'Registrar estorno').at(-1)!.click()
  await flushPromises()
}
const validatePassword = () => document.querySelector<HTMLInputElement>('[role="dialog"] input[type="password"]')
async function typeValidatePassword(text: string) {
  validatePassword()!.value = text
  validatePassword()!.dispatchEvent(new Event('input'))
  await flushPromises()
}
async function openValidate() {
  await validateButton().trigger('click')
  await flushPromises()
  document.querySelector<HTMLInputElement>('[role="dialog"] input[type="checkbox"]')!.click()
  await flushPromises()
}
async function menuOf(rowIndex: number, item: string) {
  await wrapper!.findAll('tbody tr')[rowIndex]!.get('[data-part="item-menu"]').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === item)!.click()
  await flushPromises()
}
/** "Cancelar contagem" is a button on the screen, no longer in the three dots (pending item 6). */
async function cancelCount() {
  await wrapper!.get('[data-part="cancel-action"]').trigger('click')
  await flushPromises()
}
/** A card of the drawer opens with "Resolver"; the options only show after it (pending item 5). */
async function reveal(card: ParentNode) {
  card.querySelector<HTMLButtonElement>('[data-part="resolve"]')!.click()
  await flushPromises()
}
async function type(text: string) {
  const textarea = document.querySelector<HTMLTextAreaElement>('[role="dialog"] textarea')!
  textarea.value = text
  textarea.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('ReviewView', () => {
  it('shows the header, the notices, the cards, the table and the excluded items', async () => {
    // Stock-Count 11 · case 28
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Bebidas e Bar')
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
    expect(wrapper!.get('[data-part="origin"]').text()).toBe('Bebidas e Bar')
    expect(wrapper!.get('[data-part="pendings-banner"]').text()).toContain('3 pendências')
    expect(wrapper!.get('[data-part="warnings-banner"]').text()).toContain('5 avisos')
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

  it('keeps "Validar e baixar" off with a pending and turns it on once all are resolved', async () => {
    // Stock-Count 19 · case 20
    vi.mocked(stockCountService.getPendings).mockResolvedValue(PENDINGS)
    await mountView()
    expect(validateButton().attributes()).toHaveProperty('disabled')
    wrapper!.unmount()

    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [SURPLUS, LABEL] })
    await mountView()
    expect(validateButton().attributes()).toHaveProperty('disabled')
    await resolveSurplusAndLabel()
    expect(document.querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('2 de 2 resolvidas')
    expect(wrapper!.get('[data-part="pendings-banner"]').text()).toContain('2 pendências resolvidas')
    expect(validateButton().attributes()).not.toHaveProperty('disabled')
  })

  it('shows the items the closing left unmeasured without blocking "Validar e baixar" (Stock-Count 32 §10.2, decision 145)', async () => {
    vi.mocked(stockCountService.getPendings).mockResolvedValue(CLEAR)
    await mountView()
    const without = validateButton().attributes('disabled')
    expect(wrapper!.find('[data-part="closing-missing"]').exists()).toBe(false)
    wrapper!.unmount()

    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...CLEAR, missing_at_closing: [{ id: SEMI_ITEM.item.id, name: 'Molho de tomate' }] })
    await mountView()
    const block = wrapper!.get('[data-part="closing-missing"]')
    expect(block.text()).toContain('Sem medição no fechamento')
    expect(block.text()).toContain('Molho de tomate')
    expect(validateButton().attributes('disabled')).toBe(without)
  })

  it('lists the labels not found with the hint, and keeps "Validar e baixar" off until each one is classified (case 03)', async () => {
    // Stock-Count 32 §16 · case 03; decision 154 and Q4C
    const unread = {
      item: { id: RESULT_ITEMS[4]!.id, name: 'Molho de Tomate Rústico' },
      label: { portion_id: '11111111-2222-4333-8444-555555555555', lot_code: 'L-0250', label: 'Porção 4', label_code: 'L-0250-4' },
      portioning: 'portions' as const,
      quantity: '1.000',
      lot_expired: true,
      suggested: 'discarded' as const,
    }
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [unread] })
    await mountView()
    expect(validateButton().attributes()).toHaveProperty('disabled')
    await openPendings()
    const card = document.querySelector<HTMLElement>('[data-part="unread-label"]')!
    await reveal(card)
    expect(card.querySelector('[data-part="suggested"]')!.textContent).toContain('Sugerida')
    expect(card.textContent).toContain('Descartada')
    expect(document.querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('0 de 1 resolvidas')
  })

  it('previews the pendings with the label discarded, and lists what is left to classify from the preview (Stock-Count 16, Revisão 12)', async () => {
    // Stock-Count 32 D4; Stock-Count 16, Revisão 12
    const expired = {
      item: { id: RESULT_ITEMS[4]!.id, name: 'Molho de Tomate Rústico' },
      label: { portion_id: '11111111-2222-4333-8444-555555555555', lot_code: 'L-0250', label: 'Porção 4', label_code: 'L-0250-4' },
      portioning: 'portions' as const,
      quantity: '1.000',
      lot_expired: true,
      suggested: 'discarded' as const,
    }
    const fresh = { ...expired, label: { ...expired.label, portion_id: '22222222-3333-4444-8555-666666666666', label_code: 'L-0250-5' }, lot_expired: false, suggested: 'left_without_reading' as const }
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [expired, fresh] })
    const preview = vi.spyOn(stockCountService, 'previewPendings').mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [fresh], discarded_labels: [expired] })
    await mountView()
    await openPendings()
    const card = document.querySelector<HTMLElement>('[data-part="unread-label"][data-suggested="discarded"]')!
    await reveal(card)
    ;[...card.querySelectorAll<HTMLElement>('[role="radio"]')].find((item) => item.textContent?.includes('Descartada'))!.click()
    await flushPromises()
    const textarea = card.querySelector<HTMLTextAreaElement>('textarea')!
    textarea.value = 'Porção vencida, descartada antes da contagem.'
    textarea.dispatchEvent(new Event('input'))
    await flushPromises()
    buttonIn(card, 'Confirmar')[0]!.click()
    await flushPromises()

    expect(preview).toHaveBeenLastCalledWith(expect.any(String), [expired.label.portion_id])
    const cards = [...document.querySelectorAll<HTMLElement>('[data-part="unread-label"]')]
    expect(cards.map((node) => node.getAttribute('data-suggested'))).toEqual(['left_without_reading', 'discarded'])
    expect(document.querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('1 de 2 resolvidas')
  })

  it('says why it cannot validate when the pendings cannot be read', async () => {
    // Stock-Count 19 §10.2: without the pendings, the validation stays off
    vi.mocked(stockCountService.getPendings).mockRejectedValueOnce(new Error('Network Error')).mockResolvedValue(CLEAR)
    await mountView()
    expect(wrapper!.get('[data-part="pendings-error"]').text()).toContain('Não foi possível carregar as pendências.')
    expect(validateButton().attributes()).toHaveProperty('disabled')
    await wrapper!.get('[data-part="pendings-error"]').findAll('button').find((node) => node.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.find('[data-part="pendings-error"]').exists()).toBe(false)
    expect(validateButton().attributes()).not.toHaveProperty('disabled')
  })

  it('marks a recount pending instead of asking it, and counts it as resolved (pending item 16)', async () => {
    // Stock-Count 19 §9.6: a recount is never resolved on the screen; the mark leaves the pending to the new round
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [RECOUNT] })
    await mountView()
    await openPendings()
    buttonIn(pendingCard('recount'), 'Recontagem')[0]!.click()
    await flushPromises()
    expect(pendingCard('recount').querySelector('[data-part="recount-marked"]')!.textContent).toContain('Marcado para recontagem')
    expect(document.querySelector('[role="dialog"]')!.textContent).not.toContain('Rodada 1 → 2')
    buttonIn(pendingCard('recount'), 'Desfazer')[0]!.click()
    await flushPromises()
    expect(pendingCard('recount').querySelector('[data-part="recount-marked"]')).toBeNull()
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

  it('writes the filters in the URL and asks the API on page 1', async () => {
    // Stock-Count 11 · case 34
    await mountView(SENT, 'admin', '?pagina=2')
    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por divergência')!.vm.$emit('update:modelValue', 'shortage')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ divergencia: 'faltas' })
    expect(vi.mocked(stockCountService.getResult).mock.lastCall![1]).toEqual({ search: '', groupId: null, divergence: 'shortage', page: 1 })

    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por grupo')!.vm.$emit('update:modelValue', SENT.groups[1]!.id)
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ divergencia: 'faltas', grupo: SENT.groups[1]!.id })
  })

  async function markItems(...positions: number[]) {
    for (const position of positions) await menuOf(position, 'Marcar para recontagem')
  }
  const requestButton = () => wrapper!.get('[data-part="request-recount"]')
  async function openBatch() {
    await requestButton().trigger('click')
    await flushPromises()
  }

  it('marks items and swaps "Validar e baixar" for "Pedir recontagem (N)" (pending item 16)', async () => {
    await mountView()
    expect(button('Validar e baixar')).toBeDefined()
    await markItems(0, 1)
    expect(requestButton().text()).toContain('Pedir recontagem (2)')
    expect(button('Validar e baixar')).toBeUndefined()
    expect(wrapper!.get('[data-part="validate-hint"]').text()).toContain('2 itens marcados para recontagem')
    await menuOf(0, 'Tirar da recontagem')
    expect(requestButton().text()).toContain('Pedir recontagem (1)')
  })

  it('asks the recount of all the marked items at once and goes to the progress', async () => {
    // Stock-Count 11 · case 35; pending item 16
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    const recount = vi.spyOn(stockCountService, 'requestRecountBatch').mockResolvedValue([executionItem(), executionItem()])
    await mountView()

    await markItems(0, 1)
    await openBatch()
    expect([...document.querySelectorAll('[role="dialog"] [data-part="item-name"]')].map((node) => node.textContent)).toEqual([
      RESULT_ITEMS[0]!.item.name,
      RESULT_ITEMS[1]!.item.name,
    ])
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem de 2 itens').click()
    await flushPromises()
    expect(recount).toHaveBeenCalledTimes(1)
    expect(recount).toHaveBeenCalledWith(SENT.id, {
      items: [
        { item_id: RESULT_ITEMS[0]!.id, version: 3 },
        { item_id: RESULT_ITEMS[1]!.id, version: 3 },
      ],
      reason: 'Diferença grande demais',
    })
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
  })

  it('does not read the result again once the recount takes the count back to in progress', async () => {
    // Verification V7 (2026-11-26): the refetch answered 409 RESULT_NOT_AVAILABLE three times
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    vi.spyOn(stockCountService, 'requestRecountBatch').mockResolvedValue([executionItem()])
    await mountView()
    const reads = () => [
      vi.mocked(stockCountService.getResult).mock.calls.length,
      vi.mocked(stockCountService.getResultSummary).mock.calls.length,
      vi.mocked(stockCountService.listAllResultItems).mock.calls.length,
    ]
    await markItems(0)
    const before = reads()
    vi.mocked(stockCountService.getExecution).mockResolvedValue(executionInProgress())

    await openBatch()
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem de 1 item').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
    expect(reads()).toEqual(before)
  })

  it('keeps the review, the marks and the dialog with the error when the recount fails', async () => {
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    vi.spyOn(stockCountService, 'requestRecountBatch').mockRejectedValue(new ApiError(422, 'RECOUNT_RESPONSIBLE_INVALID', 'x'))
    await mountView()
    const reads = vi.mocked(stockCountService.getResult).mock.calls.length

    await markItems(0)
    await openBatch()
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem de 1 item').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Escolha um administrador ou estoquista ativo.')
    expect(wrapper!.findAll('tbody tr').length).toBeGreaterThan(0)
    expect(requestButton().text()).toContain('Pedir recontagem (1)')
    // the failed action invalidates: the review reads its result again
    expect(vi.mocked(stockCountService.getResult).mock.calls.length).toBeGreaterThan(reads)
  })

  it('does not read the result again once the count is cancelled', async () => {
    // Verification V7 (2026-11-26): a cancelled count has no result either
    vi.spyOn(stockCountService, 'cancelExecution').mockResolvedValue(executionInProgress({ status: 'cancelled' }))
    await mountView()
    const before = vi.mocked(stockCountService.getResult).mock.calls.length
    vi.mocked(stockCountService.getExecution).mockResolvedValue(executionInProgress({ status: 'cancelled' }))

    await cancelCount()
    await type('Contagem aberta por engano')
    dialogButton('Cancelar contagem').click()
    await flushPromises()
    expect(stockCountService.cancelExecution).toHaveBeenCalled()
    expect(vi.mocked(stockCountService.getResult).mock.calls.length).toBe(before)
  })

  it('excludes an item and reads the result again', async () => {
    // Stock-Count 11 · case 36
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    const exclude = vi.spyOn(stockCountService, 'excludeItem').mockResolvedValue(executionItem({ status: 'excluded' }))
    await mountView()
    const reads = vi.mocked(stockCountService.getResultSummary).mock.calls.length

    await menuOf(0, 'Excluir item')
    await type('Garrafa quebrada no transporte')
    dialogButton('Excluir item').click()
    await flushPromises()
    expect(exclude).toHaveBeenCalledWith(SENT.id, RESULT_ITEMS[0]!.id, { version: 3, reason: 'Garrafa quebrada no transporte' })
    expect(wrapper!.text()).toContain('Item excluído.')
    expect(vi.mocked(stockCountService.getResultSummary).mock.calls.length).toBeGreaterThan(reads)
    expect(stockCountService.listExcludedItems).toHaveBeenCalledTimes(2)
  })

  it('validates with the purchases, no causes (D7), the surplus entered and the used label justified', async () => {
    // Stock-Count 11 · case 37, Stock-Count 19 · case 20; Stock-Count 32 D7
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [SURPLUS, LABEL] })
    const validate = vi.spyOn(stockCountService, 'validateExecution').mockResolvedValue(executionInProgress({ status: 'completed' }))
    await mountView()
    await resolveSurplusAndLabel()
    dialogButton('Fechar').click()
    await flushPromises()

    await openValidate()
    dialogButton('Validar e baixar').click()
    await flushPromises()

    expect(validate).toHaveBeenCalledWith(SENT.id, {
      purchases_attested: true,
      causes: [],
      accepted_surpluses: [{ item_id: SURPLUS.item.id, reason: 'Sobra conferida na câmara fria.' }],
      kept_surpluses: [],
      found_labels: [{ portion_id: LABEL.label!.portion_id, action: 'justify', reason: 'A porção continua usada na cozinha.' }],
      discards: [],
      unread_labels: [],
      irregular_pots: [],
      read_reversals: [],
    })
    expect(router.currentRoute.value.name).toBe(RESULT_ROUTE_NAME)
  })

  it('keeps "Validar e baixar" off with an irregular pot, and sends the accepted weight with the new label (case 05)', async () => {
    // Stock-Count 32 §16 · case 05, §10.2, §12 and decision 153 (revision 5: no frame)
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [POT] })
    const labels = vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue([POT_LABEL])
    const validate = vi.spyOn(stockCountService, 'validateExecution').mockResolvedValue(executionInProgress({ status: 'completed' }))
    await mountView()
    expect(validateButton().attributes()).toHaveProperty('disabled')

    await openPendings()
    buttonIn(pendingCard('pot_irregular'), 'Aceitar o peso')[0]!.click()
    await flushPromises()
    expect(labels).toHaveBeenCalledWith(SENT.id, POT.item.id)
    const dialog = [...document.querySelectorAll<HTMLElement>('[role="dialog"]')].at(-1)!
    expect(dialog.textContent).toContain('O pote pesou 1,25 kg, acima do saldo de 1 kg em mais de 5%.')
    const reason = dialog.querySelector<HTMLTextAreaElement>('textarea')!
    reason.value = 'Pote completado com molho do mesmo lote.'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    buttonIn(dialog, 'Aceitar o peso').at(-1)!.click()
    await flushPromises()
    expect(document.querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('1 de 1 resolvidas')
    dialogButton('Fechar').click()
    await flushPromises()
    expect(validateButton().attributes()).not.toHaveProperty('disabled')

    await openValidate()
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(validate).toHaveBeenCalledWith(
      SENT.id,
      expect.objectContaining({ irregular_pots: [{ portion_id: POT_LABEL.portion_id, reason: 'Pote completado com molho do mesmo lote.', reissue_label: true }] }),
    )
  })

  it('sends the reversal with the password typed at the validation; a wrong one writes nothing and clears the field (case 06)', async () => {
    // Stock-Count 32 §16 · case 06 and revision 4; Stock-Count 16 D5 and decision 172 (INVALID_PASSWORD refuses the whole validation)
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [LABEL] })
    const validate = vi
      .spyOn(stockCountService, 'validateExecution')
      .mockRejectedValueOnce(new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }))
      .mockResolvedValue(executionInProgress({ status: 'completed' }))
    await mountView()
    await reverseLabel()
    dialogButton('Fechar').click()
    await flushPromises()

    await openValidate()
    await typeValidatePassword('senha-errada')
    dialogButton('Validar e baixar').click()
    await flushPromises()

    expect(validate).toHaveBeenLastCalledWith(SENT.id, expect.objectContaining({ read_reversals: [LABEL.label!.portion_id], password: 'senha-errada', found_labels: [] }))
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Senha incorreta.')
    expect(validatePassword()!.value).toBe('')
    expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)

    await typeValidatePassword('senha-do-admin')
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(validate).toHaveBeenLastCalledWith(SENT.id, expect.objectContaining({ read_reversals: [LABEL.label!.portion_id], password: 'senha-do-admin' }))
    expect(router.currentRoute.value.name).toBe(RESULT_ROUTE_NAME)
  })

  it('shows the names of SURPLUS_WITHOUT_COST and COUNT_BALANCE_NEGATIVE', async () => {
    // Stock-Count 19 · case 21
    const refused = (code: string) =>
      new ApiError(409, code, 'x', undefined, [{ field: 'item_id', message: 'Molho de Pimenta Artesanal' }, { field: 'item_id', message: 'Vodka Importada 1 L' }])
    vi.spyOn(stockCountService, 'validateExecution').mockRejectedValueOnce(refused('SURPLUS_WITHOUT_COST')).mockRejectedValueOnce(refused('COUNT_BALANCE_NEGATIVE'))
    await mountView()
    await openValidate()
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(document.querySelector('[data-part="validate-error"]')!.textContent).toContain('Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.')
    expect(document.querySelector('[data-part="refused-names"]')!.textContent).toBe('Molho de Pimenta ArtesanalVodka Importada 1 L')

    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(document.querySelector('[data-part="validate-error"]')!.textContent).toContain('A baixa deixaria o estoque negativo. Peça a recontagem dos insumos.')
    expect(document.querySelector('[data-part="refused-names"]')!.textContent).toBe('Molho de Pimenta ArtesanalVodka Importada 1 L')
  })

  it('turns the dialog into F06 on VALIDATION_PENDINGS and "Ver pendências" opens the drawer', async () => {
    // Stock-Count 19 §7 and §9.7
    vi.spyOn(stockCountService, 'validateExecution').mockRejectedValue(
      new ApiError(409, 'VALIDATION_PENDINGS', 'x', undefined, [{ field: 'recount', message: 'Cerveja Long Neck 355 ml' }]),
    )
    await mountView()
    const reads = vi.mocked(stockCountService.getPendings).mock.calls.length
    await openValidate()
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [RECOUNT] })
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Apareceu uma pendência')
    expect(document.querySelector('[data-part="new-pending"]')!.textContent).toContain('Cerveja Long Neck 355 ml: meça de novo')
    expect(vi.mocked(stockCountService.getPendings).mock.calls.length).toBeGreaterThan(reads)

    dialogButton('Ver pendências').click()
    await flushPromises()
    expect(document.querySelector('[data-part="pending"][data-kind="recount"]')).not.toBeNull()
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

  it('validates without reading the divergent items: there are no causes to send (D7)', async () => {
    // Stock-Count 32 D7: the screen has no cause column, so the body goes with `causes: []`
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [] })
    const validate = vi.spyOn(stockCountService, 'validateExecution').mockResolvedValue(executionInProgress({ status: 'completed' }))
    await mountView()

    await openValidate()
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(stockCountService.listAllResultItems).not.toHaveBeenCalledWith(expect.anything(), 'shortage')
    expect(validate).toHaveBeenCalledWith(SENT.id, expect.objectContaining({ causes: [], read_reversals: [] }))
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
