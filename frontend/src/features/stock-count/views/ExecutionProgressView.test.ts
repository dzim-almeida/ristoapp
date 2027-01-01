import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { EXECUTION_ROUTE_NAME, MEASURE_ROUTE_NAME, OVERVIEW_ROUTE_NAME } from '../constants'
import { ASSIGNED_EVENT, executionInProgress, executionItem, ITEM_GROUP_OPTIONS, NOW, page, PENDING_ITEM, RESPONSIBLES, SALES_DAY, SEMI_ITEM } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
import { LATER_ROUTES, signIn } from '../test-support/test-utils'
import type { Execution } from '../types'
import ExecutionProgressView from './ExecutionProgressView.vue'

const SELF = { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza' }
const MINE = executionInProgress({ responsible: SELF })
let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(NOW)
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
  vi.spyOn(stockCountService, 'listExecutionEvents').mockResolvedValue(page([]))
  vi.spyOn(stockCountService, 'listAllExecutionItems').mockResolvedValue([executionItem()])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(execution: Execution | Error | 'loading', role: Role = 'stockist') {
  signIn(role)
  if (execution === 'loading') vi.spyOn(stockCountService, 'getExecution').mockReturnValue(new Promise(() => {}))
  else if (execution instanceof Error) vi.spyOn(stockCountService, 'getExecution').mockRejectedValue(execution)
  else vi.spyOn(stockCountService, 'getExecution').mockResolvedValue(execution)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/execucoes/:executionId', name: EXECUTION_ROUTE_NAME, component: ExecutionProgressView },
      ...LATER_ROUTES.filter((record) => record.name !== EXECUTION_ROUTE_NAME),
    ],
  })
  await router.push(`/contagem/execucoes/${MINE.id}`)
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

/** The cards of the fixture with their own owner, state and submission (Stock-Count 56). */
const CARLA = { id: '3d4e5f60-7182-4c9d-8e1f-2a3b4c5d6e7f', name: 'Carla Lima' }
function withCards(base: Execution, patches: Array<Partial<Execution['groups'][number]>>): Execution {
  return { ...base, groups: base.groups.map((card, index) => ({ ...card, ...patches[index] })) }
}
const SENT = { submitted_at: '2026-11-24T13:30:00Z', submitted_by_name: 'Rafael Souza' }
const names = () => wrapper!.findAll('[data-part="group-card"]').map((node) => node.get('[data-part="card-open"] > span > span').text())
const dialogButton = (text: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === text)!

describe('ExecutionProgressView', () => {
  it('shows the responsible, the progress and the cards; the stockist only reads how many are sent', async () => {
    // Stock-Count 10 · case 32; Stock-Count 56 · cases 01 and 12
    await mountView(executionInProgress({ responsible: SELF, progress: { total: 15, counted: 14, pending: 0, excluded: 1 } }))

    expect(wrapper!.get('h1').text()).toBe('Câmara fria — sexta')
    expect(wrapper!.get('[data-part="code"]').text()).toBe('CT-0031')
    expect(wrapper!.get('[data-part="responsible"]').text()).toBe('Rafael Souza')
    expect(wrapper!.get('[data-part="modality"]').text()).toBe('Cega')
    expect(wrapper!.get('[data-part="started"]').text()).toBe('Hoje, 07:32')
    expect(wrapper!.get('[data-part="origin"]').text()).toBe('Contagem avulsa')
    expect(wrapper!.get('[data-part="instructions"]').text()).toContain('Contar primeiro a geladeira do salão.')
    expect(wrapper!.text()).toContain('2 insumos desta contagem também estão em CT-0030')
    expect(wrapper!.findAll('[data-part="group-card"]')).toHaveLength(3)
    expect(wrapper!.get('#groups-title').text()).toBe('Grupos')
    expect(wrapper!.text()).toContain('O responsável mede e envia cada grupo.')
    expect(wrapper!.text()).not.toContain('Categorias')
    expect(wrapper!.find('[data-part="status-banner"]').exists()).toBe(false)
    // The stockist has no button to finalize: only the count of the cards sent
    expect(button('Finalizar contagem')).toBeUndefined()
    expect(button('Enviar contagem')).toBeUndefined()
    expect(wrapper!.get('[data-part="submit-missing"]').text()).toBe('0 de 3 grupos enviados. O administrador finaliza a contagem.')
  })

  it('keeps the footer of the admin at the foot of the page, with the cards left to send and the button off (UI 18)', async () => {
    // Stock-Count 56 · cases 05 and 06
    await mountView(withCards(executionInProgress({ responsible: SELF }), [SENT]), 'admin')

    const bar = wrapper!.get('[data-part="primary-action"]')
    expect(bar.classes()).toEqual(expect.arrayContaining(['sticky', 'bottom-4']))
    expect(bar.get('[data-part="submit-missing"]').text()).toBe('1 de 3 grupos enviados.')
    expect(bar.get('[data-part="missing-cards"]').text()).toBe('Faltam enviar: Bebidas do Salão, Descartáveis.')
    expect(bar.findAll('button').map((node) => node.text())).toEqual(['Finalizar contagem'])
    expect(bar.get('button').attributes()).toHaveProperty('disabled')
    expect(wrapper!.get('header').find('[data-part="primary-action"]').exists()).toBe(false)
  })

  it('finalizes once every card is sent, after the confirmation with the cut', async () => {
    // Stock-Count 56 · case 07
    const finalize = vi.spyOn(stockCountService, 'finalizeExecution').mockResolvedValue(MINE)
    await mountView(withCards(executionInProgress({ responsible: SELF }), [SENT, SENT, SENT]), 'admin')

    expect(wrapper!.get('[data-part="submit-missing"]').text()).toBe('Todos os grupos foram enviados.')
    expect(wrapper!.find('[data-part="missing-cards"]').exists()).toBe(false)
    expect(button('Finalizar contagem')!.attributes()).not.toHaveProperty('disabled')
    await button('Finalizar contagem')!.trigger('click')
    await flushPromises()
    expect(finalize).not.toHaveBeenCalled()
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    expect(dialog.textContent).toContain('Finalizar a contagem CT-0031?')
    expect(dialog.textContent).toContain('Corte: ao finalizar, hoje (24/11/2026)')
    dialogButton('Finalizar contagem').click()
    await flushPromises()
    expect(finalize).toHaveBeenCalledWith(MINE.id)
    expect(wrapper!.text()).toContain('Contagem finalizada. Agora é com a conferência.')
  })

  it('shows the cards of the user first, with the responsible of each and the badge "Seu grupo"', async () => {
    // Stock-Count 56 · cases 02 and 03
    await mountView(withCards(executionInProgress({ responsible: CARLA }), [{ responsible: CARLA }, { responsible: SELF }, { responsible: CARLA }]))

    expect(names()).toEqual(['Bebidas do Salão', 'Insumos Secos e Grãos', 'Descartáveis'])
    const cards = wrapper!.findAll('[data-part="group-card"]')
    expect(cards[0]!.get('[data-part="card-mine"]').text()).toBe('Seu grupo')
    expect(cards[0]!.get('[data-part="card-responsible"]').text()).toContain('Responsável: Rafael Souza')
    expect(cards[1]!.find('[data-part="card-mine"]').exists()).toBe(false)
    expect(cards[1]!.get('[data-part="card-responsible"]').text()).toContain('Responsável: Carla Lima')
  })

  it('points "Continuar em" to the first open card of the user, and opens it', async () => {
    // Stock-Count 56 · case 04
    await mountView(withCards(executionInProgress({ responsible: CARLA }), [{ responsible: CARLA }, { responsible: SELF }, { responsible: SELF }]))

    expect(wrapper!.text()).toContain('Continuar em Bebidas do Salão')
    await button('Continuar em Bebidas do Salão')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(MEASURE_ROUTE_NAME)
    expect(router.currentRoute.value.params.groupId).toBe(MINE.groups[1]!.id)
  })

  it('sends the card of the user after the confirmation, with the notice', async () => {
    // Stock-Count 56 · case 08
    const submit = vi.spyOn(stockCountService, 'submitCard').mockResolvedValue(MINE)
    await mountView(withCards(executionInProgress({ responsible: SELF }), [{ counted: 5 }]))

    await wrapper!.get('[data-part="card-actions"] button').trigger('click')
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Enviar o grupo Insumos Secos e Grãos?')
    dialogButton('Enviar grupo').click()
    await flushPromises()
    expect(submit).toHaveBeenCalledWith(MINE.id, MINE.groups[0]!.id)
    expect(wrapper!.text()).toContain('Grupo Insumos Secos e Grãos enviado.')
  })

  it('names the items left of a card without calling the API, and opens the pending ones', async () => {
    // Stock-Count 56 · case 09
    const submit = vi.spyOn(stockCountService, 'submitCard')
    vi.spyOn(stockCountService, 'listExecutionItems').mockResolvedValue(page([PENDING_ITEM], { total_items: 1 }))
    await mountView(executionInProgress({ responsible: SELF }))

    await wrapper!.get('[data-part="card-actions"] button').trigger('click')
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Ainda há insumos sem medição neste grupo')
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Farinha de Trigo')
    dialogButton('Ver itens pendentes').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(MEASURE_ROUTE_NAME)
    expect(router.currentRoute.value.params.groupId).toBe(MINE.groups[0]!.id)
    expect(router.currentRoute.value.query).toEqual({ aba: 'pendentes' })
  })

  it('lets the admin send a card of another person and assign it, and offers nothing to the stockist', async () => {
    // Stock-Count 56 · cases 10 and 11
    const submit = vi.spyOn(stockCountService, 'submitCard').mockResolvedValue(MINE)
    const assign = vi.spyOn(stockCountService, 'assignCard').mockResolvedValue(MINE)
    const base = withCards(executionInProgress({ responsible: CARLA }), [{ counted: 5 }, SENT])
    await mountView(base, 'admin')

    const first = wrapper!.findAll('[data-part="group-card"]')[0]!
    expect(first.get('[data-part="card-actions"]').text()).toContain('Enviar no lugar de Carla')
    expect(first.get('[data-part="card-actions"]').text()).toContain('Atribuir')
    // A card already sent only goes back (Stock-Count 71)
    expect(wrapper!.findAll('[data-part="group-card"]')[1]!.get('[data-part="card-actions"]').text()).toBe('Reabrir grupo')

    await first.findAll('[data-part="card-actions"] button')[0]!.trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Você vai enviá-lo no lugar dele.')
    dialogButton('Enviar grupo').click()
    await flushPromises()
    expect(submit).toHaveBeenCalledWith(MINE.id, MINE.groups[0]!.id)

    await first.findAll('[data-part="card-actions"] button')[1]!.trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Atribuir o grupo Insumos Secos e Grãos')
    dialogButton('Assumir eu mesmo').click()
    await flushPromises()
    expect(assign).toHaveBeenCalledWith(MINE.id, MINE.groups[0]!.id, SELF.id)
    expect(wrapper!.text()).toContain('Você assumiu o grupo Insumos Secos e Grãos.')

    wrapper!.unmount()
    await mountView(base)
    expect(wrapper!.find('[data-part="card-actions"]').exists()).toBe(false)
  })

  it('offers "Iniciar contagem" disabled to the admin who is not the responsible of a draft, and offers to assume', async () => {
    // Stock-Count 10 · case 33; the draft does not change (Stock-Count 56 §8.1)
    const assign = vi.spyOn(stockCountService, 'assignExecution').mockResolvedValue(MINE)
    await mountView(executionInProgress({ status: 'draft', started_at: null }), 'admin')

    expect(button('Iniciar contagem')!.attributes()).toHaveProperty('disabled')
    expect(wrapper!.get('[data-part="primary-hint"]').text()).toBe('Assuma a contagem para iniciar.')
    expect(wrapper!.get('[data-part="status-banner"]').text()).toContain('Você não é o responsável por esta contagem (Marcos Silva). Assuma a contagem para medir.')
    await button('Assumir contagem')!.trigger('click')
    await flushPromises()
    expect(assign).toHaveBeenCalledWith(MINE.id, SELF.id)
  })

  it('keeps the count without cards: "Faltam n insumos" and the pending dialog, without calling the API', async () => {
    // Stock-Count 10 · case 34; Stock-Count 56 · case 12
    const finalize = vi.spyOn(stockCountService, 'finalizeExecution')
    vi.spyOn(stockCountService, 'listExecutionItems').mockResolvedValue(page([PENDING_ITEM], { total_items: 8 }))
    await mountView(executionInProgress({ responsible: SELF, origin: 'ad_hoc', routine: null, scope: 'items', groups: [] }), 'admin')

    expect(wrapper!.get('[data-part="submit-missing"]').text()).toBe('Faltam 8 insumos para finalizar a contagem.')
    expect(wrapper!.get('#groups-title').text()).toBe('Insumos')
    expect(button('Finalizar contagem')!.attributes()).not.toHaveProperty('disabled')
    await button('Finalizar contagem')!.trigger('click')
    await flushPromises()
    expect(finalize).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('8 pendências')
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Farinha de Trigo')

    dialogButton('Ver itens pendentes').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(MEASURE_ROUTE_NAME)
    expect(router.currentRoute.value.params.groupId).toBe('todos')
    expect(router.currentRoute.value.query).toEqual({ aba: 'pendentes' })
  })

  it.each([
    ['awaiting_validation', 'Contagem finalizada. Aguardando a conferência e a validação do administrador. As medições não podem mais ser alteradas.'],
    ['cancelled', 'Contagem cancelada por Marcos Silva em 24/11 às 09:10. Motivo: "Contagem aberta por engano." As medições ficam guardadas.'],
  ] as const)('shows the %s banner without actions', async (status, text) => {
    // Stock-Count 10 · case 35; Stock-Count 56 · case 26
    await mountView(
      executionInProgress({
        responsible: SELF,
        status,
        cancelled_at: status === 'cancelled' ? '2026-11-24T12:10:00Z' : null,
        cancelled_by_name: status === 'cancelled' ? 'Marcos Silva' : null,
        cancel_reason: status === 'cancelled' ? 'Contagem aberta por engano.' : null,
      }),
    )

    expect(wrapper!.get('[data-part="status-banner"]').text()).toBe(text)
    expect(button('Finalizar contagem')).toBeUndefined()
    expect(wrapper!.findAll('[data-part="group-card"]')).toHaveLength(3)
    expect(wrapper!.find('[data-part="card-actions"]').exists()).toBe(false)
  })

  it('offers "Iniciar contagem" for a draft', async () => {
    // Stock-Count 10 · case 36
    const start = vi.spyOn(stockCountService, 'startExecution').mockResolvedValue(MINE)
    await mountView(executionInProgress({ responsible: SELF, status: 'draft', started_at: null }))

    expect(button('Finalizar contagem')).toBeUndefined()
    expect(wrapper!.get('[data-part="started"]').text()).toBe('Ainda não iniciada')
    await button('Iniciar contagem')!.trigger('click')
    await flushPromises()
    expect(start).toHaveBeenCalledWith(MINE.id)
    expect(wrapper!.text()).toContain('Contagem iniciada.')
  })

  it('shows one card for an ad hoc count without groups', async () => {
    // Stock-Count 10 · case 37
    await mountView(executionInProgress({ responsible: SELF, origin: 'ad_hoc', routine: null, scope: 'items', groups: [] }))

    expect(wrapper!.get('h1').text()).toBe('Câmara fria — sexta')
    const cards = wrapper!.findAll('[data-part="group-card"]')
    expect(cards).toHaveLength(1)
    expect(cards[0]!.text()).toContain('Insumos da contagem')
    expect(cards[0]!.find('[data-part="card-responsible"]').exists()).toBe(false)
    await cards[0]!.get('[data-part="card-open"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe(`/contagem/execucoes/${MINE.id}/grupos/todos`)
  })

  it('shows the loading, the error and the 404', async () => {
    // Stock-Count 10 · case 38
    await mountView('loading')
    expect(wrapper!.find('[aria-busy="true"]').exists()).toBe(true)
    wrapper!.unmount()

    await mountView(new Error('Network Error'))
    expect(wrapper!.text()).toContain('Não foi possível carregar a contagem')
    expect(button('Tentar novamente')).toBeDefined()
    wrapper!.unmount()

    await mountView(new ApiError(404, 'EXECUTION_NOT_FOUND', 'x'))
    expect(wrapper!.text()).toContain('Contagem não encontrada')
    expect(wrapper!.text()).toContain('Ela pode ter sido removida ou não pertence a esta empresa.')
  })

  it('lets only the admin assign and cancel the count from the buttons on the screen', async () => {
    // Stock-Count 56 · case 28
    const cancel = vi.spyOn(stockCountService, 'cancelExecution').mockResolvedValue(MINE)
    await mountView(MINE)
    expect(wrapper!.find('[data-part="cancel-action"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="assign-action"]').exists()).toBe(false)
    wrapper!.unmount()

    await mountView(MINE, 'admin')
    expect(button('Atribuir contagem')).toBeDefined()
    await wrapper!.get('[data-part="cancel-action"]').trigger('click')
    await flushPromises()
    const reason = document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Contagem aberta por engano.'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    dialogButton('Cancelar contagem').click()
    await flushPromises()

    expect(cancel).toHaveBeenCalledWith(MINE.id, 'Contagem aberta por engano.')
    expect(router.currentRoute.value.name).toBe(OVERVIEW_ROUTE_NAME)
  })
})

describe('ExecutionProgressView on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())
  const progressBars = () => [...document.querySelectorAll('[role="progressbar"]')].filter((bar) => bar.getAttribute('aria-label')?.startsWith('Progresso da contagem'))

  it('turns the total into a bar fixed at the top, before the card, with one progress bar of the count', async () => {
    // Stock-Count 13 · case 19
    mockScreenWidth(390)
    await mountView(executionInProgress({ responsible: SELF, progress: { total: 15, counted: 6, pending: 9, excluded: 0 } }))

    const bar = wrapper!.get('[data-part="total-bar"]')
    expect(bar.classes()).toEqual(expect.arrayContaining(['sticky', 'top-16']))
    expect(bar.text().replace(/\s+/g, ' ')).toBe('6 de 15 insumos contados0/3 grupos')
    const card = document.querySelector('[data-part="execution-card"]')!
    expect(Boolean(bar.element.compareDocumentPosition(card) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true)
    expect(progressBars()).toHaveLength(1)
    expect(wrapper!.find('[data-part="counted"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="counters"]').exists()).toBe(true)
  })

  it('keeps the total in the card off the phone', async () => {
    // Stock-Count 13 · case 19
    mockScreenWidth(1280)
    await mountView(executionInProgress({ responsible: SELF, progress: { total: 15, counted: 6, pending: 9, excluded: 0 } }))

    expect(wrapper!.find('[data-part="total-bar"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="counted"]').text()).toBe('6')
    expect(progressBars()).toHaveLength(1)
  })

  it('shows the trail with the change of responsible (Stock-Count 14 · case 8)', async () => {
    vi.mocked(stockCountService.listExecutionEvents).mockResolvedValue(page([ASSIGNED_EVENT]))
    await mountView(executionInProgress())

    const trail = wrapper!.get('[aria-labelledby="timeline-title"]')
    expect(trail.text()).toContain('Histórico da contagem')
    expect(trail.get('[data-part="event-title"]').text()).toBe('Responsável alterado')
    expect(trail.get('[data-part="event-detail"]').text()).toBe('De Marcos Silva para Davi Santos.')
    expect(trail.text()).toContain('Carlos André')
  })

  it('offers "Ler etiquetas" to the responsible with a semi-prepared item, and counts the labels per group', async () => {
    // Stock-Count 19 · case 17
    vi.mocked(stockCountService.listAllExecutionItems).mockResolvedValue([
      executionItem(),
      { ...SEMI_ITEM, labels_read: 3, pots_weighed: 1, groups: [{ id: ITEM_GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos' }] },
    ])
    await mountView(MINE)

    expect(button('Ler etiquetas da contagem')).toBeTruthy()
    // Stock-Count 32 §10.8: the label counters leave the summary; the labels stay on the category card
    expect(wrapper!.find('[data-part="labels-read"]').exists()).toBe(false)
    expect(wrapper!.findAll('[data-part="group-labels"]').map((node) => node.text())).toContain('3 etiquetas · 1 pote')
    expect(wrapper!.find('[data-part="pots-weighed"]').exists()).toBe(false)
    const cards = wrapper!.findAll('[data-part="group-labels"]').map((node) => node.text())
    expect(cards).toEqual(['3 etiquetas · 1 pote', 'sem etiquetas', 'sem etiquetas'])

    await button('Ler etiquetas da contagem')!.trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Leia em qualquer ordem.')
  })

  it('hides "Ler etiquetas" without a semi-prepared item, without an own card with one, and once the card is sent', async () => {
    // Stock-Count 19 · case 17; Stock-Count 56 · case 12
    await mountView(MINE)
    expect(button('Ler etiquetas da contagem')).toBeUndefined()
    wrapper!.unmount()

    const semi = [{ ...SEMI_ITEM, groups: [{ id: ITEM_GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos' }] }]
    vi.mocked(stockCountService.listAllExecutionItems).mockResolvedValue(semi)
    // The card of the semi-prepared item is another person's
    await mountView(withCards(executionInProgress({ responsible: SELF }), [{ responsible: CARLA }]), 'admin')
    expect(button('Ler etiquetas da contagem')).toBeUndefined()
    wrapper!.unmount()

    // The card is the user's but already sent
    await mountView(withCards(executionInProgress({ responsible: SELF }), [SENT]))
    expect(button('Ler etiquetas da contagem')).toBeUndefined()
    wrapper!.unmount()

    await mountView(withCards(executionInProgress({ responsible: SELF }), [{ responsible: SELF }]))
    expect(button('Ler etiquetas da contagem')).toBeDefined()
  })
})

describe('ExecutionProgressView, the day of sales (Stock-Count 61 · case 10)', () => {
  const closing = () => withCards(executionInProgress({ responsible: SELF, sales_day: SALES_DAY }), [SENT, SENT, SENT])
  const open = async () => {
    await mountView(closing(), 'admin')
    await button('Finalizar contagem')!.trigger('click')
    await flushPromises()
  }

  it('finalizes with the day shown in the dialog', async () => {
    const finalize = vi.spyOn(stockCountService, 'finalizeExecution').mockResolvedValue(closing())
    await open()
    dialogButton('Finalizar contagem').click()
    await flushPromises()
    expect(finalize).toHaveBeenCalledWith(MINE.id, '2026-11-23')
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it('keeps the dialog open with the refusal of the day in the field', async () => {
    const message = 'O último dia de vendas deve ficar entre 22/11/2026 e 24/11/2026.'
    vi.spyOn(stockCountService, 'finalizeExecution').mockRejectedValue(new ApiError(422, 'SALES_DAY_INVALID', message))
    await open()
    dialogButton('Finalizar contagem').click()
    await flushPromises()
    expect(document.querySelector('[role="dialog"] [data-part="error"]')!.textContent).toContain(message)
    expect(wrapper!.text()).not.toContain('Contagem finalizada. Agora é com a conferência.')
  })

  it('reopens a sent group from its card, after the confirmation (Stock-Count 71 · cases 16 and 17)', async () => {
    const reopen = vi.spyOn(stockCountService, 'reopenCard').mockResolvedValue(undefined)
    await mountView(withCards(executionInProgress({ responsible: SELF }), [{ ...SENT, responsible: SELF }]))

    await button('Reabrir grupo')!.trigger('click')
    await flushPromises()
    dialogButton('Reabrir grupo').click()
    await flushPromises()

    expect(reopen).toHaveBeenCalledWith(MINE.id, MINE.groups[0]!.id)
    expect(wrapper!.text()).toContain('Grupo Insumos Secos e Grãos reaberto.')
  })
})
