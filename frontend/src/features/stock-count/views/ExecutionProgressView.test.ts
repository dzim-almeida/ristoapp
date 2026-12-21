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
import { ASSIGNED_EVENT, executionInProgress, executionItem, ITEM_GROUP_OPTIONS, NOW, page, PENDING_ITEM, RESPONSIBLES, SEMI_ITEM } from '../test-support/fixtures'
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

describe('ExecutionProgressView', () => {
  it('shows the responsible the card, the progress, the groups and "Enviar contagem"', async () => {
    // Stock-Count 10 · case 32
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
    // The section is "Grupos", with groups or not (Stock-Count 41)
    expect(wrapper!.get('#groups-title').text()).toBe('Grupos')
    expect(wrapper!.text()).not.toContain('Categorias')
    expect(button('Enviar contagem')!.attributes()).not.toHaveProperty('disabled')
    expect(wrapper!.find('[data-part="status-banner"]').exists()).toBe(false)
  })

  it('keeps the primary action in the bar at the foot of the page, with what is left to send (UI 18)', async () => {
    // case 47
    await mountView(executionInProgress({ responsible: SELF }))

    const bar = wrapper!.get('[data-part="primary-action"]')
    expect(bar.classes()).toEqual(expect.arrayContaining(['sticky', 'bottom-4']))
    expect(bar.get('[data-part="submit-missing"]').text()).toBe('Faltam 8 insumos para enviar a contagem.')
    expect(bar.findAll('button').map((node) => node.text())).toEqual(['Enviar contagem'])
    // not in the header any more
    expect(wrapper!.get('header').find('[data-part="primary-action"]').exists()).toBe(false)
  })

  it('submits without pending items', async () => {
    const submit = vi.spyOn(stockCountService, 'submitExecution').mockResolvedValue(MINE)
    await mountView(executionInProgress({ responsible: SELF, progress: { total: 15, counted: 14, pending: 0, excluded: 1 } }))

    await button('Enviar contagem')!.trigger('click')
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    // Stock-Count 19: the confirmation says the cut first
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    // F11 (2026-12-04): before the first send, the cut is the moment of the send
    expect(dialog.textContent).toContain('Corte: ao enviar, hoje (24/11/2026)')
    ;[...dialog.querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === 'Enviar contagem')!.click()
    await flushPromises()
    expect(submit).toHaveBeenCalledWith(MINE.id)
    expect(wrapper!.text()).toContain('Contagem enviada.')
  })

  it('disables "Enviar contagem" for the admin who is not the responsible, and offers to assume', async () => {
    // Stock-Count 10 · case 33
    const assign = vi.spyOn(stockCountService, 'assignExecution').mockResolvedValue(MINE)
    await mountView(executionInProgress(), 'admin')

    expect(button('Enviar contagem')!.attributes()).toHaveProperty('disabled')
    expect(wrapper!.get('[data-part="primary-hint"]').text()).toBe('Assuma a contagem para enviar.')
    expect(wrapper!.get('[data-part="status-banner"]').text()).toContain('Você não é o responsável por esta contagem (Marcos Silva). Assuma a contagem para medir.')
    await button('Assumir contagem')!.trigger('click')
    await flushPromises()
    expect(assign).toHaveBeenCalledWith(MINE.id, SELF.id)
  })

  it('opens the pending dialog without calling the submit', async () => {
    // Stock-Count 10 · case 34
    const submit = vi.spyOn(stockCountService, 'submitExecution')
    vi.spyOn(stockCountService, 'listExecutionItems').mockResolvedValue(page([PENDING_ITEM], { total_items: 8 }))
    await mountView(MINE)

    await button('Enviar contagem')!.trigger('click')
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('8 pendências')
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Farinha de Trigo')

    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Ver itens pendentes')!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(MEASURE_ROUTE_NAME)
    expect(router.currentRoute.value.params.groupId).toBe(MINE.groups[0]!.id)
    expect(router.currentRoute.value.query).toEqual({ aba: 'pendentes' })
  })

  it.each([
    ['awaiting_validation', 'Contagem enviada. Aguardando validação do administrador. As medições não podem mais ser alteradas.'],
    ['cancelled', 'Contagem cancelada por Marcos Silva em 24/11 às 09:10. Motivo: "Contagem aberta por engano." As medições ficam guardadas.'],
  ] as const)('shows the %s banner without actions', async (status, text) => {
    // Stock-Count 10 · case 35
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
    expect(button('Enviar contagem')).toBeUndefined()
    // Stock-Count 32 §10.8: the whole card opens the category; no button, no "Ver" (E02n)
    expect(wrapper!.findAll('[data-part="group-card"]')).toHaveLength(3)
    expect(wrapper!.findAll('[data-part="group-card"] button')).toHaveLength(0)
  })

  it('offers "Iniciar contagem" for a draft', async () => {
    // Stock-Count 10 · case 36
    const start = vi.spyOn(stockCountService, 'startExecution').mockResolvedValue(MINE)
    await mountView(executionInProgress({ responsible: SELF, status: 'draft', started_at: null }))

    expect(button('Enviar contagem')).toBeUndefined()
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
    await cards[0]!.trigger('click')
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

  it('lets the stockist responsible cancel the own count from the button on the screen', async () => {
    const cancel = vi.spyOn(stockCountService, 'cancelExecution').mockResolvedValue(MINE)
    await mountView(MINE)

    expect(wrapper!.find('[data-part="assign-action"]').exists()).toBe(false)
    await wrapper!.get('[data-part="cancel-action"]').trigger('click')
    await flushPromises()
    const reason = document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Contagem aberta por engano.'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Cancelar contagem')!.click()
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
    expect(bar.text().replace(/\s+/g, ' ')).toBe('6 de 15 insumos contados')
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

  it('hides "Ler etiquetas" without a semi-prepared item and from who is not the responsible', async () => {
    // Stock-Count 19 · case 17
    await mountView(MINE)
    expect(button('Ler etiquetas da contagem')).toBeUndefined()
    wrapper!.unmount()

    vi.mocked(stockCountService.listAllExecutionItems).mockResolvedValue([SEMI_ITEM])
    await mountView(executionInProgress(), 'admin')
    expect(button('Ler etiquetas da contagem')).toBeUndefined()
  })
})
