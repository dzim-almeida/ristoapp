import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, reactive } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { useReviewState } from '../composables/useReviewState'
import { MOVEMENTS_ROUTE_NAME } from '../constants'
import { PENDINGS, RESULT_ITEMS } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import type { Pending, UnreadLabel } from '../types'
import PendingsDrawer from './PendingsDrawer.vue'

const [, SURPLUS, USED] = PENDINGS.required as [Pending, Pending, Pending]
const POT: Pending = {
  kind: 'pot_irregular',
  item: { id: RESULT_ITEMS[4]!.id, name: 'Molho de Tomate Rústico' },
  label: { portion_id: 'd3e4f5a6-b7c8-4d9e-8f0a-1b2c3d4e5f60', lot_code: 'L-0240', label: 'Lote inteiro', label_code: 'L-0240' },
  quantity: '0.250',
  tolerance: '0.050',
  reason: null,
  exit: null,
  use_id: null,
}
const EXPIRED: UnreadLabel = {
  item: { id: RESULT_ITEMS[4]!.id, name: 'Molho de Tomate Rústico' },
  label: { portion_id: '11111111-2222-4333-8444-555555555555', lot_code: 'L-0250', label: 'Porção 4', label_code: 'L-0250-4' },
  portioning: 'portions',
  quantity: '1.000',
  lot_expired: true,
  suggested: 'discarded',
}
const FRESH: UnreadLabel = { ...EXPIRED, label: { ...EXPIRED.label, portion_id: '22222222-3333-4444-8555-666666666666', label_code: 'L-0250-5' }, lot_expired: false, suggested: 'left_without_reading' }

let wrapper: VueWrapper | undefined
let events: unknown[][] = []

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  events = []
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function open(props: Record<string, unknown>) {
  const router = testRouter()
  router.addRoute({ path: '/movimentacoes', name: MOVEMENTS_ROUTE_NAME, component: { render: () => null } })
  await router.push('/contagem')
  const drawer: object = PendingsDrawer
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(drawer, { open: true, ...props })) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return router
}
const root = () => document.body
const card = (kind: string) => root().querySelector<HTMLElement>(`[data-part="pending"][data-kind="${kind}"]`)!
const unreadCard = (suggested: string) => root().querySelector<HTMLElement>(`[data-part="unread-label"][data-suggested="${suggested}"]`)!
const buttonIn = (node: ParentNode, text: string) => [...node.querySelectorAll<HTMLButtonElement>('button')].find((item) => item.textContent?.trim() === text)!
/** The card opens with "Resolver"; the options only show after it (pending item 5). */
async function reveal(node: ParentNode) {
  node.querySelector<HTMLButtonElement>('[data-part="resolve"]')!.click()
  await flushPromises()
}
async function choose(node: ParentNode, title: string) {
  ;[...node.querySelectorAll<HTMLElement>('[role="radio"]')].find((item) => item.textContent?.includes(title))!.click()
  await flushPromises()
}
async function type(node: ParentNode, text: string) {
  const textarea = node.querySelector<HTMLTextAreaElement>('textarea')!
  textarea.value = text
  textarea.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('PendingsDrawer', () => {
  it('counts the pendings and the labels not found, and says what is left (F14n-A2, F15n)', async () => {
    // Stock-Count 32 §10.2 · frame F14n-A2
    const state = reactive(useReviewState())
    await open({
      pendings: PENDINGS.required,
      unreadLabels: [EXPIRED, FRESH],
      resultOf: (itemId: string) => RESULT_ITEMS.find((item) => item.id === itemId),
      resolutionOf: (pending: Pending) => state.resolutionOf(pending),
      labelResolutionOf: (portionId: string) => state.resolutionOfLabel(portionId),
    })
    expect(root().querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('0 de 5 resolvidas')
    expect(root().textContent).toContain('Os lançamentos só são feitos ao validar a contagem.')
  })

  it('a surplus: "Entrada na sobra" needs a reason; "Manter o estoque atual" needs none (case 04b)', async () => {
    // Stock-Count 32 §10.2, decision 87 and D3
    const state = reactive(useReviewState())
    const router = await open({
      pendings: [SURPLUS],
      unreadLabels: [],
      resultOf: (itemId: string) => RESULT_ITEMS.find((item) => item.id === itemId),
      resolutionOf: (pending: Pending) => state.resolutionOf(pending),
      labelResolutionOf: (portionId: string) => state.resolutionOfLabel(portionId),
      'onEntry': (pending: Pending, reason: string) => {
        state.resolveSurplusEntry(pending.item.id, reason)
        events.push(['entry', reason])
      },
      'onKept': () => events.push(['kept']),
    })
    expect(router).toBeTruthy()
    // Collapsed: "Resolver" and "Recontagem" side by side, no options yet
    expect(card('surplus_above_tolerance').textContent).not.toContain('Entrada na sobra')
    expect(buttonIn(card('surplus_above_tolerance'), 'Recontagem')).toBeDefined()
    await reveal(card('surplus_above_tolerance'))
    expect(card('surplus_above_tolerance').textContent).toContain('Entrada na sobra')
    expect(card('surplus_above_tolerance').textContent).toContain('Manter o estoque atual')
    expect(card('surplus_above_tolerance').querySelector('[data-part="movements-link"]')).not.toBeNull()
    expect(buttonIn(card('surplus_above_tolerance'), 'Confirmar').disabled).toBe(true)
    await choose(card('surplus_above_tolerance'), 'Manter o estoque atual')
    buttonIn(card('surplus_above_tolerance'), 'Confirmar').click()
    await flushPromises()
    expect(events).toEqual([['kept']])
    await choose(card('surplus_above_tolerance'), 'Entrada na sobra')
    buttonIn(card('surplus_above_tolerance'), 'Confirmar').click()
    await flushPromises()
    expect(card('surplus_above_tolerance').textContent).toContain('Motivo da entrada')
    await type(card('surplus_above_tolerance'), 'Entrada conferida com a nota.')
    buttonIn(card('surplus_above_tolerance'), 'Confirmar').click()
    await flushPromises()
    expect(events.at(-1)).toEqual(['entry', 'Entrada conferida com a nota.'])
  })

  it('lists the labels left to classify apart from the discarded ones, which keep their resolution (Stock-Count 16, Revisão 12)', async () => {
    await open({
      pendings: [],
      unreadLabels: [FRESH],
      discardedLabels: [EXPIRED],
      resultOf: () => undefined,
      resolutionOf: () => null,
      labelResolutionOf: (portionId: string) => (portionId === EXPIRED.label.portion_id ? { kind: 'discard', cause: 'Vencida', reason: 'Porção vencida, descartada antes da contagem.' } : null),
    })
    const cards = [...root().querySelectorAll<HTMLElement>('[data-part="unread-label"]')]
    expect(cards.map((node) => node.getAttribute('data-suggested'))).toEqual(['left_without_reading', 'discarded'])
    expect(buttonIn(cards[1]!, 'Desfazer')).toBeTruthy()
    expect(document.querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('1 de 2 resolvidas')
  })

  it('a label not found: "Descartada" with a justification of 9 characters does not resolve, and asks no PIN (case 04a)', async () => {
    // Stock-Count 32 §16 · case 04a
    await open({ pendings: [], unreadLabels: [EXPIRED], resultOf: () => undefined, resolutionOf: () => null, labelResolutionOf: () => null, onDiscard: (...args: unknown[]) => events.push(['discard', ...args]) })
    const node = unreadCard('discarded')
    expect(node.textContent).not.toContain('Como resolver')
    await reveal(node)
    expect(node.textContent).toContain('Sugerida')
    expect(node.textContent).toContain('Descartada')
    await choose(node, 'Descartada')
    expect(node.textContent).toContain('Motivo do descarte')
    expect(node.textContent).not.toContain('PIN')
    await type(node, 'x'.repeat(9))
    expect(buttonIn(node, 'Confirmar').disabled).toBe(false)
    buttonIn(node, 'Confirmar').click()
    await flushPromises()
    expect(events).toEqual([])
    expect(node.textContent).toContain('Mínimo de 10 caracteres.')
  })

  it('a label not found: a justified discard resolves with the cause of the list, and "Saída sem leitura" needs nothing else (case 04)', async () => {
    // Stock-Count 32 §10.2 · decision 154 and D4
    await open({ pendings: [], unreadLabels: [EXPIRED, FRESH], resultOf: () => undefined, resolutionOf: () => null, labelResolutionOf: () => null, onDiscard: (...args: unknown[]) => events.push(['discard', ...args]), onUnread: (label: UnreadLabel) => events.push(['unread', label.label.portion_id]) })
    const expired = unreadCard('discarded')
    await reveal(expired)
    await choose(expired, 'Descartada')
    await type(expired, 'Porção vencida, descartada antes da contagem.')
    buttonIn(expired, 'Confirmar').click()
    await flushPromises()
    expect(events[0]).toEqual(['discard', EXPIRED, 'Vencida', 'Porção vencida, descartada antes da contagem.'])
    const fresh = unreadCard('left_without_reading')
    await reveal(fresh)
    await choose(fresh, 'Saída sem leitura')
    buttonIn(fresh, 'Confirmar').click()
    await flushPromises()
    expect(events.at(-1)).toEqual(['unread', FRESH.label.portion_id])
  })

  it('a pot not found takes only "Saída sem leitura"; a portion keeps both options (Stock-Count 31, Revisão 2)', async () => {
    const pot: UnreadLabel = { ...FRESH, portioning: 'whole', label: { ...FRESH.label, label: 'Lote inteiro' }, suggested: 'discarded' }
    await open({ pendings: [], unreadLabels: [pot, EXPIRED], resultOf: () => undefined, resolutionOf: () => null, labelResolutionOf: () => null })
    const titles = (node: HTMLElement) => [...node.querySelectorAll('[role="radio"]')].map((item) => item.textContent)
    const [potNode, portionNode] = [...root().querySelectorAll<HTMLElement>('[data-part="unread-label"]')] as [HTMLElement, HTMLElement]
    await reveal(potNode)
    await reveal(portionNode)
    expect(titles(potNode)).toHaveLength(1)
    expect(potNode.textContent).toContain('Saída sem leitura')
    expect(potNode.textContent).toContain('O pote saiu sem leitura')
    expect(potNode.textContent).not.toContain('Descartada')
    expect(titles(portionNode)).toHaveLength(2)
    expect(portionNode.textContent).toContain('Descartada')
  })

  it('asks the recount of the marked items from its foot; without marks there is no button (Stock-Count 32 and 58)', async () => {
    const base = { pendings: [], resultOf: () => undefined, resolutionOf: () => null, labelResolutionOf: () => null }
    await open(base)
    expect(buttonIn(root(), 'Pedir recontagem (0)')).toBeUndefined()
    expect(root().textContent).not.toContain('Pedir recontagem')
    wrapper!.unmount()
    document.body.innerHTML = ''
    await open({ ...base, recountCount: 2, onRequestRecount: () => events.push(['request']) })
    buttonIn(root(), 'Pedir recontagem (2)').click()
    expect(events).toEqual([['request']])
  })

  it('writes one reason for every surplus still open and not marked for the recount (Stock-Count 32 D3)', async () => {
    const other = (id: string): Pending => ({ ...SURPLUS, item: { ...SURPLUS.item, id } })
    const [first, second, resolved, marked] = [other('s1'), other('s2'), other('s3'), other('s4')]
    await open({
      pendings: [first, second, resolved, marked, USED],
      resultOf: () => undefined,
      resolutionOf: (pending: Pending) => (pending === resolved ? { kind: 'surplus', resolution: { kind: 'kept' } } : null),
      labelResolutionOf: () => null,
      recountMarked: (itemId: string) => itemId === 's4',
      onEntryAll: (pendings: Pending[], reason: string) => events.push(['all', pendings.map((pending) => pending.item.id), reason]),
    })
    const bulk = () => root().querySelector<HTMLElement>('[data-part="surplus-all"]')!
    buttonIn(bulk(), 'Dar entrada em todas as sobras (2)').click()
    await flushPromises()
    await type(bulk(), 'x'.repeat(9))
    buttonIn(bulk(), 'Confirmar').click()
    await flushPromises()
    expect(events).toEqual([])
    expect(bulk().textContent).toContain('ao menos 10 caracteres')
    await type(bulk(), 'Compra sem nota lançada.')
    buttonIn(bulk(), 'Confirmar').click()
    await flushPromises()
    expect(events).toEqual([['all', ['s1', 's2'], 'Compra sem nota lançada.']])
  })

  it('does not offer the single reason for one surplus only', async () => {
    await open({ pendings: [SURPLUS], resultOf: () => undefined, resolutionOf: () => null, labelResolutionOf: () => null })
    expect(root().querySelector('[data-part="surplus-all"]')).toBeNull()
  })

  it('a used label: "Estornar leitura" only when the reading is the way it left; otherwise only "Justificar" (F14n-A2)', async () => {
    // Stock-Count 32 §10.3 and D5
    await open({
      pendings: [USED],
      unreadLabels: [],
      resultOf: () => undefined,
      resolutionOf: () => null,
      labelResolutionOf: () => null,
      onReverse: () => events.push(['reverse']),
      onJustify: () => events.push(['justify']),
    })
    await reveal(card('used_label_found'))
    buttonIn(card('used_label_found'), 'Estornar leitura').click()
    buttonIn(card('used_label_found'), 'Justificar').click()
    expect(events).toEqual([['reverse'], ['justify']])
    expect(card('used_label_found').querySelector('[data-part="movements-link"]')).toBeNull()
  })

  it('a used label that left by count takes only the justification', async () => {
    // Stock-Count 32 §10.3 (Revisão 1: "Devolver" sai da F04n)
    await open({ pendings: [{ ...USED, exit: 'count' }], unreadLabels: [], resultOf: () => undefined, resolutionOf: () => null, labelResolutionOf: () => null })
    await reveal(card('used_label_found'))
    expect(buttonIn(card('used_label_found'), 'Estornar leitura')).toBeUndefined()
    expect(buttonIn(card('used_label_found'), 'Justificar')).toBeDefined()
  })

  it('a pot weighed above its balance: "Aceitar o peso" opens the dialog and "Recontagem" asks the recount (case 05)', async () => {
    // Stock-Count 32 §1 item 2, §10.2 and decision 153 (revision 5: no frame)
    await open({
      pendings: [POT],
      unreadLabels: [],
      resultOf: () => undefined,
      resolutionOf: () => null,
      labelResolutionOf: () => null,
      onPot: (pending: Pending) => events.push(['pot', pending.label!.portion_id]),
      onRecount: (pending: Pending) => events.push(['recount', pending.item.id]),
    })
    expect(card('pot_irregular').textContent).not.toContain('ainda não tem tela')
    buttonIn(card('pot_irregular'), 'Aceitar o peso').click()
    buttonIn(card('pot_irregular'), 'Recontagem').click()
    expect(events).toEqual([
      ['pot', POT.label!.portion_id],
      ['recount', POT.item.id],
    ])
  })

  it('a pot whose weight is accepted is resolved and can be undone', async () => {
    // Stock-Count 32 §10.2 and §12: the decision stays on the screen until the validation
    await open({
      pendings: [POT],
      unreadLabels: [],
      resultOf: () => undefined,
      resolutionOf: () => ({ kind: 'pot', resolution: { reason: 'Pote completado com molho do mesmo lote.', reissueLabel: true } }),
      labelResolutionOf: () => null,
      onUndo: (pending: Pending) => events.push(['undo', pending.kind]),
    })
    expect(root().querySelector('[data-part="pendings-resolved"]')!.textContent).toContain('1 de 1 resolvidas')
    expect(card('pot_irregular').querySelector('[data-part="resolution"]')!.textContent).toContain('Peso aceito')
    buttonIn(card('pot_irregular'), 'Desfazer').click()
    expect(events).toEqual([['undo', 'pot_irregular']])
  })
})
