import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, reactive } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { useReviewState } from '../composables/useReviewState'
import { MOVEMENTS_ROUTE_NAME, ORDER_ROUTE_NAME } from '../constants'
import { PENDINGS, RESULT_ITEMS } from '../fixtures'
import { testRouter } from '../test-utils'
import type { Pending } from '../types'
import FoundLabelDialog from './FoundLabelDialog.vue'
import PendingsDrawer from './PendingsDrawer.vue'
import ResolveSurplusDialog from './ResolveSurplusDialog.vue'
import WarningsDrawer from './WarningsDrawer.vue'

const [RECOUNT, SURPLUS, LABEL] = PENDINGS.required as [Pending, Pending, Pending]
let wrapper: VueWrapper | undefined
let events: unknown[][] = []

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  events = []
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function open(component: object, props: Record<string, unknown>) {
  const router = testRouter()
  router.addRoute({ path: '/movimentacoes', name: MOVEMENTS_ROUTE_NAME, component: { render: () => null } })
  router.addRoute({ path: '/producao/ordens/:orderId', name: ORDER_ROUTE_NAME, component: { render: () => null } })
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(component, { open: true, ...props })) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return router
}
const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const buttons = (root: ParentNode, text: string) => [...root.querySelectorAll<HTMLButtonElement>('button')].filter((node) => node.textContent?.trim() === text)
const button = (text: string) => buttons(dialog(), text)[0]!
async function choose(title: string) {
  ;[...dialog().querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.includes(title))!.click()
  await flushPromises()
}
async function type(text: string) {
  const textarea = dialog().querySelector<HTMLTextAreaElement>('textarea')!
  textarea.value = text
  textarea.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('PendingsDrawer', () => {
  it('shows the three kinds, and resolving or undoing changes "{n} de {m} resolvidas"', async () => {
    // Stock-Count 19 · case 12
    const state = reactive(useReviewState())
    const router = await open(PendingsDrawer, {
      pendings: PENDINGS.required,
      resultOf: (itemId: string) => RESULT_ITEMS.find((item) => item.id === itemId),
      resolutionOf: (pending: Pending) => state.resolutionOf(pending),
      onRecount: (pending: Pending) => events.push(['recount', pending.kind]),
      onResolve: (pending: Pending, choice?: string) => events.push(['resolve', pending.kind, choice]),
      onUndo: (pending: Pending) => state.undo(pending),
    })
    const cards = () => [...dialog().querySelectorAll<HTMLElement>('[data-part="pending"]')]
    expect(cards().map((card) => card.dataset.kind)).toEqual(['recount', 'surplus_above_tolerance', 'used_label_found'])
    expect(cards()[0]!.querySelector('[data-part="pending-reason"]')!.textContent?.trim()).toBe('Bebidas · outra contagem gravou este insumo depois do marco')
    expect(cards()[1]!.querySelector('[data-part="pending-reason"]')!.textContent?.trim()).toBe('Bebidas · sobra acima da tolerância de 2,25 un')
    expect(cards()[2]!.querySelector('h3')!.textContent).toBe('Porção 3 de Molho de Pimenta Artesanal')
    const link = cards()[0]!.querySelector<HTMLAnchorElement>('[data-part="movements-link"]')!
    expect(link.target).toBe('_blank')
    expect(router.resolve(link.getAttribute('href')!).query).toEqual({ busca: 'Cerveja Long Neck 355 ml' })
    expect(dialog().querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('0 de 3 resolvidas')

    buttons(cards()[0]!, 'Pedir recontagem')[0]!.click()
    buttons(cards()[1]!, 'Resolver')[0]!.click()
    buttons(cards()[2]!, 'Justificar')[0]!.click()
    expect(events).toEqual([
      ['recount', 'recount'],
      ['resolve', 'surplus_above_tolerance', undefined],
      ['resolve', 'used_label_found', 'justify'],
    ])

    state.acceptSurplus(SURPLUS.item.id, 'Sobra conferida na câmara fria.')
    state.resolveLabel(LABEL.label!.portion_id, 'return')
    await flushPromises()
    expect(dialog().querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('2 de 3 resolvidas')
    expect([...dialog().querySelectorAll('[data-part="resolution"]')].map((node) => node.textContent?.trim())).toEqual([
      'Sobra aceita sem explicação',
      'Devolvida pela contagem',
    ])
    buttons(cards()[2]!, 'Desfazer')[0]!.click()
    await flushPromises()
    expect(dialog().querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('1 de 3 resolvidas')
    expect(state.resolutionOf(RECOUNT)).toBeNull()
  })
})

describe('ResolveSurplusDialog', () => {
  it('needs the justification to accept, and sends the recount and the exclusion to their dialogs', async () => {
    // Stock-Count 19 · case 13
    await open(ResolveSurplusDialog, {
      pending: SURPLUS,
      item: RESULT_ITEMS[1],
      onAccept: (reason: string) => events.push(['accept', reason]),
      onRecount: () => events.push(['recount']),
      onExclude: () => events.push(['exclude']),
      onPurchase: () => events.push(['purchase']),
    })
    expect(dialog().textContent).toContain('Refrigerante Cola Lata 350 ml: sobra de 3 un')
    expect(dialog().textContent).toContain('Acima da tolerância de 2,25 un (5% do marco).')

    await choose('Aceitar sem explicação')
    await type('Curta')
    button('Aceitar a sobra').click()
    await flushPromises()
    expect(dialog().textContent).toContain('Explique o motivo com ao menos 10 caracteres.')
    expect(events).toEqual([])
    await type('Sobra conferida na câmara fria.')
    button('Aceitar a sobra').click()

    await choose('Pedir recontagem')
    button('Pedir recontagem').click()
    await choose('Excluir o insumo da contagem')
    button('Excluir o insumo').click()
    await choose('Lançar a compra que faltou')
    button('Abrir Movimentações').click()
    expect(events).toEqual([['accept', 'Sobra conferida na câmara fria.'], ['recount'], ['exclude'], ['purchase']])
  })
})

describe('FoundLabelDialog', () => {
  it('gives the label back or justifies it', async () => {
    // Stock-Count 19 · case 14
    await open(FoundLabelDialog, { pending: LABEL, unit: 'kg', onConfirm: (...args: unknown[]) => events.push(args) })
    expect(dialog().textContent).toContain('Porção 3 já foi usada')
    expect(dialog().textContent).toContain('Entra 0,5 kg como sobra da contagem e a etiqueta volta a "Guardada".')
    button('Devolver pela contagem').click()

    await choose('Justificar')
    await type('Etiqueta caiu da embalagem.')
    // The option card and the footer button share the text: the footer comes last
    buttons(dialog(), 'Justificar').at(-1)!.click()
    expect(events).toEqual([['return'], ['justify', 'Etiqueta caiu da embalagem.']])
  })
})

describe('WarningsDrawer', () => {
  it('shows the five warnings with their texts and links', async () => {
    // Stock-Count 19 · case 15
    const opened = vi.spyOn(window, 'open').mockReturnValue(null)
    await open(WarningsDrawer, { warnings: PENDINGS.warnings, cutAt: PENDINGS.cut_at, unitOf: () => 'un' })
    const titles = [...dialog().querySelectorAll('[data-part="warning-title"]')].map((node) => node.textContent)
    expect(titles).toEqual([
      'Consumo real abaixo do estimado: Suco Integral de Laranja 1 L',
      'OP-0112 aberta no corte',
      'OP-0113 concluída durante a medição',
      'Vodka Importada 1 L recontado depois do corte',
      'Entrada lançada depois do marco: Refrigerante Cola Lata 350 ml',
    ])
    expect(dialog().querySelectorAll('[data-part="warning-text"]')[0]!.textContent).toBe('Saíram 2 un e as OPs estimam 6 un. Falta lançar uma compra?')
    expect(dialog().querySelectorAll('[data-part="warning-text"]')[4]!.textContent).toBe('Refrigerante Cola Lata 350 ml, 10 un, recebida antes: entra no esperado.')
    expect([...dialog().querySelectorAll('a')].map((node) => node.textContent?.trim())).toEqual(['Ver OP', 'Ver OP', 'Ver entradas'])

    button('Nova Entrada').click()
    expect(opened).toHaveBeenCalledWith('/movimentacoes', '_blank', 'noopener')
  })
})
