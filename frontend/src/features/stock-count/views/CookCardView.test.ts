import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseDecimalInput, BaseProgress, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { COOK_CARD_ROUTE_NAME, MY_COUNTS_ROUTE_NAME } from '../constants'
import { stockCountService } from '../service'
import { cookCard, cookExecution, cookItem, NOW, page, PENDING_ITEM, SEMI_ITEM } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn } from '../test-support/test-utils'
import type { CookExecution, ExecutionItem } from '../types'
import CookCardView from './CookCardView.vue'

const CARD = cookCard()
const ID = cookExecution().id
const SENT = { submitted_at: '2026-11-24T13:30:00Z', submitted_by_name: 'Rafael Souza' }
let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date', 'setTimeout', 'clearTimeout'] })
  vi.setSystemTime(NOW)
})

afterEach(() => {
  wrapper?.unmount()
  vi.unstubAllGlobals()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

const pendingItem = { ...PENDING_ITEM, other_executions: undefined } as unknown as ExecutionItem
async function mountView(execution: CookExecution | Error, items: ExecutionItem[] | Error = [cookItem(), pendingItem], cardId = CARD.id) {
  signIn('cook')
  const detail = vi.spyOn(stockCountService, 'getCookExecution')
  if (execution instanceof Error) detail.mockRejectedValue(execution)
  else detail.mockResolvedValue(execution)
  const list = vi.spyOn(stockCountService, 'listExecutionItems')
  if (items instanceof Error) list.mockRejectedValue(items)
  else list.mockResolvedValue(page(items))
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem/minhas', name: MY_COUNTS_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/minhas/:executionId/cartoes/:cardId', name: COOK_CARD_ROUTE_NAME, component: CookCardView },
    ],
  })
  await router.push(`/contagem/minhas/${ID}/cartoes/${cardId}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 30_000 } } }) }]] } },
  )
  await flushPromises()
}

const inputs = () => wrapper!.findAllComponents(BaseDecimalInput)
const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)
const dialogButton = (text: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === text)!

describe('CookCardView', () => {
  it('measures his card blind: editable items, no balance, "Enviar grupo" at the foot', async () => {
    // Stock-Count 57 · case 15
    await mountView(cookExecution())

    expect(wrapper!.get('h1').text()).toBe('Bebidas do Salão')
    expect(wrapper!.get('[data-part="count-title"]').text()).toBe('Câmara fria — sexta · CT-0031')
    expect(wrapper!.get('[data-part="card-state"]').text()).toBe('FALTAM 4')
    expect(wrapper!.get('[data-part="card-progress"]').text()).toContain('2 de 6')
    expect(inputs().some((input) => !input.props('disabled'))).toBe(true)
    expect(wrapper!.find('[data-part="expected"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toMatch(/Estoque atual|R\$|diferença/i)
    expect(wrapper!.get('[data-part="card-missing"]').text()).toBe('Faltam 4 insumos.')
    expect(button('Enviar grupo')).toBeDefined()
    expect(wrapper!.findAll('[data-part="measure-item"]')).toHaveLength(2)
    expect(vi.mocked(stockCountService.listExecutionItems).mock.calls.at(-1)![1]).toMatchObject({ groupId: CARD.id })
  })

  it('drops a measured item from "Pendentes" on the way back, with a skeleton while the other tab loads (Stock-Count 57, Revisão 3)', async () => {
    let items: ExecutionItem[] = [pendingItem]
    await mountView(cookExecution())
    const list = vi.mocked(stockCountService.listExecutionItems)
    list.mockImplementation(async (_id, query) => page(items.filter((item) => !query.status || item.status === query.status)))
    vi.spyOn(stockCountService, 'saveMeasurements').mockImplementation(async () => {
      const saved: ExecutionItem = { ...pendingItem, status: 'counted', total: '2.000', version: 2 }
      items = [saved]
      return saved
    })
    const openTab = async (tab: string) => {
      wrapper!.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', tab)
      await flushPromises()
    }
    const cards = () => wrapper!.findAll('[data-part="measure-item"]')

    await openTab('pending')
    inputs()[0]!.vm.$emit('update:modelValue', '2')
    await vi.advanceTimersByTimeAsync(600)
    await flushPromises()
    expect(cards()).toHaveLength(1)

    await openTab('all')
    await openTab('pending')
    expect(cards()).toHaveLength(0)

    // A tab never read shows no list of the other one while it loads
    list.mockImplementation(() => new Promise(() => {}))
    await openTab('counted')
    expect(cards()).toHaveLength(0)
  })

  it('shows the instructions of the count', async () => {
    // Stock-Count 57 · case 16
    await mountView(cookExecution())
    expect(wrapper!.get('[data-part="instructions"]').text()).toContain('Instruções')
    expect(wrapper!.get('[data-part="instructions"]').text()).toContain('Contar primeiro a geladeira do salão.')
    wrapper!.unmount()

    await mountView(cookExecution({ instructions: null }))
    expect(wrapper!.find('[data-part="instructions"]').exists()).toBe(false)
  })

  it('saves a measurement as the measurement of the others does', async () => {
    // Stock-Count 57 · case 17
    const save = vi.spyOn(stockCountService, 'saveMeasurements').mockResolvedValue(cookItem({ version: 4, total: '43.000' }))
    vi.spyOn(stockCountService, 'getCookExecution')
    await mountView(cookExecution())

    inputs()[1]!.vm.$emit('update:modelValue', '7')
    await vi.advanceTimersByTimeAsync(600)
    await flushPromises()
    expect(save).toHaveBeenCalledTimes(1)
    expect(save.mock.calls[0]![0]).toBe(ID)
  })

  it('opens the pending dialog without calling the API, and "Ver pendentes" opens the pending tab', async () => {
    // Stock-Count 57 · case 19
    const submit = vi.spyOn(stockCountService, 'submitCookCard')
    await mountView(cookExecution())

    await button('Enviar grupo')!.trigger('click')
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Ainda há insumos sem medição neste grupo')
    const scrolled = vi.spyOn(Element.prototype, 'scrollIntoView')
    dialogButton('Ver itens pendentes').click()
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ aba: 'pendentes' })
    // The router keeps the position on a filter of the count, so the screen goes to the list itself
    expect(scrolled.mock.contexts).toContain(wrapper!.get('[data-part="items-card"]').element)
  })

  it('sends the card after the confirmation, shows the notice and turns read only', async () => {
    // Stock-Count 57 · case 20
    const done = cookExecution({ cards: [cookCard({ counted: 6, ...SENT })] })
    const submit = vi.spyOn(stockCountService, 'submitCookCard').mockResolvedValue(done)
    await mountView(cookExecution({ cards: [cookCard({ counted: 6 })] }))

    expect(wrapper!.get('[data-part="card-missing"]').text()).toBe('Todos os insumos estão medidos.')
    await button('Enviar grupo')!.trigger('click')
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('reabra o grupo enquanto a contagem não for finalizada')
    vi.mocked(stockCountService.getCookExecution).mockResolvedValue(done)
    dialogButton('Enviar grupo').click()
    await flushPromises()

    expect(submit).toHaveBeenCalledWith(ID, CARD.id)
    expect(wrapper!.text()).toContain('Grupo Bebidas do Salão enviado.')
    expect(button('Enviar grupo')).toBeUndefined()
    expect(inputs().every((input) => input.props('disabled'))).toBe(true)
    expect(wrapper!.get('[data-part="sent-banner"]').text()).toContain('Enviado por você às 10:30. O grupo está só para leitura. Para corrigir, reabra o grupo.')
  })

  it('reads a sent card, with the name of the admin when he sent it', async () => {
    // Stock-Count 57 · case 22 and 23
    await mountView(cookExecution({ cards: [cookCard({ counted: 6, ...SENT })] }))
    expect(wrapper!.get('[data-part="sent-banner"]').text()).toContain('Enviado por você às')
    expect(wrapper!.get('[data-part="card-state"]').text()).toBe('ENVIADO')
    expect(wrapper!.get('[data-part="card-state"]').classes()).toContain('text-success-text')
    expect(wrapper!.getComponent(BaseProgress).props('tone')).toBe('success')
    expect(button('Enviar grupo')).toBeUndefined()
    wrapper!.unmount()

    await mountView(cookExecution({ cards: [cookCard({ counted: 6, submitted_at: SENT.submitted_at, submitted_by_name: 'Carla Lima' })] }))
    expect(wrapper!.get('[data-part="sent-banner"]').text()).toContain('Enviado por Carla Lima às')
  })

  it('keeps a count sent to the admin read only, with no footer', async () => {
    await mountView(cookExecution({ status: 'awaiting_validation', cards: [cookCard({ counted: 6, ...SENT })] }))
    expect(wrapper!.find('[data-part="cook-card-footer"]').exists()).toBe(false)
    expect(inputs().every((input) => input.props('disabled'))).toBe(true)
  })

  it('offers "Ler etiquetas" for a semi-prepared item of the card, with the camera only', async () => {
    // Stock-Count 57 · case 21
    await mountView(cookExecution(), [cookItem(), { ...SEMI_ITEM, other_executions: undefined } as unknown as ExecutionItem])

    await button('Ler etiquetas')!.trigger('click')
    await flushPromises()
    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.textContent).toContain('Ler etiquetas')
    expect(dialog.textContent).toContain('Chame o administrador para ler a etiqueta')
  })

  it('has no "Ler etiquetas" without a semi-prepared item', async () => {
    await mountView(cookExecution())
    expect(button('Ler etiquetas')).toBeUndefined()
  })

  it('says the count is not with him any more on a 404', async () => {
    // Stock-Count 57 · case 24
    await mountView(new ApiError(404, 'EXECUTION_NOT_FOUND', 'x'), [])
    expect(wrapper!.text()).toContain('Esta contagem não está mais com você')
    expect(wrapper!.text()).toContain('Ela pode ter sido finalizada, cancelada ou validada, ou o grupo foi atribuído a outra pessoa.')
    await button('Voltar para Minhas contagens')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(MY_COUNTS_ROUTE_NAME)
  })

  it('says the card is not with him when the detail does not have it, or the server refuses it', async () => {
    // Stock-Count 57 · case 25
    await mountView(cookExecution(), [cookItem()], '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80')
    expect(wrapper!.text()).toContain('Este grupo não está com você')
    expect(wrapper!.text()).toContain('O administrador atribuiu este grupo a outra pessoa. Seus grupos estão em Minhas contagens.')
    wrapper!.unmount()

    await mountView(cookExecution(), new ApiError(403, 'CARD_NOT_YOURS', 'x'))
    expect(wrapper!.text()).toContain('Este grupo não está com você')
  })

  it('shows the error with "Tentar novamente" when the network fails', async () => {
    await mountView(new Error('Network Error'), [])
    expect(wrapper!.text()).toContain('Não foi possível carregar o grupo')
    expect(button('Tentar novamente')).toBeDefined()
  })

  it('lets the cook reopen his group and measure again; a count finalized meanwhile says so (Stock-Count 71 · cases 16 to 18)', async () => {
    const reopen = vi.spyOn(stockCountService, 'reopenCard').mockResolvedValue(undefined)
    await mountView(cookExecution({ cards: [cookCard({ counted: 6, ...SENT })] }))
    expect(wrapper!.get('[data-part="sent-banner"]').text()).toContain('Para corrigir, reabra o grupo.')
    vi.mocked(stockCountService.getCookExecution).mockResolvedValue(cookExecution({ cards: [cookCard({ counted: 6 })] }))

    await wrapper!.get('[data-part="reopen-card"]').trigger('click')
    await flushPromises()
    dialogButton('Reabrir grupo').click()
    await flushPromises()

    expect(reopen).toHaveBeenCalledWith(ID, CARD.id)
    expect(wrapper!.text()).toContain(`Grupo ${CARD.name} reaberto.`)
    expect(inputs().some((input) => !input.props('disabled'))).toBe(true)
    wrapper!.unmount()
    document.body.innerHTML = ''

    reopen.mockRejectedValue(new ApiError(409, 'EXECUTION_STATUS_INVALID', 'x'))
    await mountView(cookExecution({ cards: [cookCard({ counted: 6, ...SENT })] }))
    vi.mocked(stockCountService.getCookExecution).mockResolvedValue(cookExecution({ status: 'awaiting_validation', cards: [cookCard({ counted: 6, ...SENT })] }))
    await wrapper!.get('[data-part="reopen-card"]').trigger('click')
    await flushPromises()
    dialogButton('Reabrir grupo').click()
    await flushPromises()

    expect(wrapper!.text()).toContain('O grupo não foi reaberto: a contagem já foi finalizada ou cancelada.')
    expect(wrapper!.find('[data-part="reopen-card"]').exists()).toBe(false)
  })

  it('measures one item at a time on the phone, blind, and sends the card in the mode', async () => {
    // Stock-Count 70 · case 15
    mockScreenWidth(390)
    const one = { ...cookExecution(), cards: [cookCard({ total: 1, counted: 0 })] }
    await mountView(one, [pendingItem])
    let item = pendingItem
    vi.spyOn(stockCountService, 'listAllExecutionItems').mockImplementation(async () => [item])
    vi.spyOn(stockCountService, 'saveMeasurements').mockImplementation(async () => (item = { ...pendingItem, status: 'counted', total: '2.000', version: 2 }))
    vi.spyOn(stockCountService, 'submitCookCard').mockResolvedValue({ ...one, cards: [{ ...one.cards[0]!, counted: 1, ...SENT }] })
    const screen = () => document.querySelector('[data-part="measure-mode"]')!
    const tap = async (label: string) => {
      ;[...screen().querySelectorAll('button')].find((node) => node.textContent?.trim() === label)!.click()
      await flushPromises()
    }

    expect(wrapper!.get('header').find('[data-part="measure-mode-entry"]').exists()).toBe(true)
    await button('Medir um por vez')!.trigger('click')
    await flushPromises()
    expect(stockCountService.listAllExecutionItems).toHaveBeenCalledWith(ID, CARD.id)
    expect(screen().querySelector('[data-part="expected"]')).toBeNull()
    await tap('2')
    await tap('Próximo item')
    await tap('Enviar grupo')
    dialogButton('Enviar grupo').click()
    await flushPromises()
    expect(screen().querySelector('h2')!.textContent).toBe('Grupo enviado')
    expect([...screen().querySelectorAll('button')].some((node) => node.textContent?.trim() === 'Próximo grupo')).toBe(false)
    await tap('Sair do modo medição')
    expect(document.querySelector('[data-part="measure-mode"]')).toBeNull()
  })
})
