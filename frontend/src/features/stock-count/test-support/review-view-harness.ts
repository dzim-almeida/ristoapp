// The harness of the ReviewView tests: the counts of the review, the mocks of the API, the mount
// of the screen and the helpers that drive the drawer and the dialogs.
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'
import { OVERVIEW_ROUTE_NAME, REVIEW_ROUTE_NAME } from '@/features/stock-count/constants'
import { executionInProgress, executionItem, NOW, page, PENDINGS, POT_LABEL, RESPONSIBLES, RESULT_ITEMS, RESULT_SUMMARY, SEMI_ITEM } from '@/features/stock-count/test-support/fixtures'
import { requireAdmin } from '@/features/stock-count/route'
import { stockCountService } from '@/features/stock-count/service'
import { LATER_ROUTES, signIn } from '@/features/stock-count/test-support/test-utils'
import type { Execution, Pending, Pendings } from '@/features/stock-count/types'
import ReviewView from '@/features/stock-count/views/ReviewView.vue'

export const SENT = executionInProgress({ status: 'awaiting_validation', submitted_at: '2026-11-24T12:15:00Z', progress: { total: 15, counted: 14, pending: 0, excluded: 1 } })
export const [RECOUNT, SURPLUS, LABEL] = PENDINGS.required as [Pending, Pending, Pending]
/** The pot of POT_LABEL weighed 1,25 kg over a balance of 1 kg (decision 153). */
export const POT: Pending = {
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
export const CLEAR: Pendings = { ...PENDINGS, required: [], warnings: [] }
export const EXCLUDED = executionItem({
  id: '9e0f1a2b-3c4d-4e5f-8a6b-7c8d9e0f1a2b',
  status: 'excluded',
  item: { ...executionItem().item, name: 'Água com Gás 500 ml' },
  excluded: { reason: 'Garrafa quebrada, item descontinuado.', by: 'Carlos André', at: '2026-11-24T12:00:00Z' },
})

export let wrapper: VueWrapper | undefined
export let router: Router

/** Registers the hooks of the review tests: the spies of the API, the fake clock and the cleanup. */
export function setupReviewView(): void {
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
    vi.spyOn(stockCountService, 'getReviewDraft').mockResolvedValue({ version: 0, draft: { surpluses: [], labels: [], pots: [], recounts: [] }, updated_at: null, updated_by_name: null })
    vi.spyOn(stockCountService, 'saveReviewDraft').mockImplementation(async (_id, body) => ({ version: body.version + 1, draft: body.draft, updated_at: NOW.toISOString(), updated_by_name: 'Marina Alves' }))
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
}

export async function mountView(execution: Execution | Error = SENT, role: Role = 'admin', query = '') {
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

export const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)
export const dialogButton = (text: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === text)!
export const validateButton = () => button('Validar e baixar')!
export async function openPendings() {
  await wrapper!.get('[data-part="pendings-banner"]').findAll('button').find((node) => node.text() === 'Ver detalhes')!.trigger('click')
  await flushPromises()
}
export const pendingCard = (kind: Pending['kind']) => document.querySelector<HTMLElement>(`[data-part="pending"][data-kind="${kind}"]`)!
export const buttonIn = (root: ParentNode, text: string) => [...root.querySelectorAll<HTMLButtonElement>('button')].filter((node) => node.textContent?.trim() === text)
/** Resolves the surplus and the label of PENDINGS on the screen, through the drawer and the dialogs. */
/** Stock-Count 32 D3 and §10.3: the surplus is entered on its card, and the used label is justified (F04n). */
export async function resolveSurplusAndLabel() {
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
export async function reverseLabel() {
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
export const validatePassword = () => document.querySelector<HTMLInputElement>('[role="dialog"] input[type="password"]')
export async function typeValidatePassword(text: string) {
  validatePassword()!.value = text
  validatePassword()!.dispatchEvent(new Event('input'))
  await flushPromises()
}
export async function openValidate() {
  await validateButton().trigger('click')
  await flushPromises()
  document.querySelector<HTMLInputElement>('[role="dialog"] input[type="checkbox"]')!.click()
  await flushPromises()
}
export async function menuOf(rowIndex: number, item: string) {
  await wrapper!.findAll('tbody tr')[rowIndex]!.get('[data-part="item-menu"]').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === item)!.click()
  await flushPromises()
}
/** "Cancelar contagem" is a button on the screen, no longer in the three dots (pending item 6). */
export async function cancelCount() {
  await wrapper!.get('[data-part="cancel-action"]').trigger('click')
  await flushPromises()
}
/** A card of the drawer opens with "Resolver"; the options only show after it (pending item 5). */
export async function reveal(card: ParentNode) {
  card.querySelector<HTMLButtonElement>('[data-part="resolve"]')!.click()
  await flushPromises()
}
export async function type(text: string) {
  const textarea = document.querySelector<HTMLTextAreaElement>('[role="dialog"] textarea')!
  textarea.value = text
  textarea.dispatchEvent(new Event('input'))
  await flushPromises()
}
