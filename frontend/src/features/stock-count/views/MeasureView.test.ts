import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseDecimalInput, BaseIconButton, BaseInput, BaseProgress, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { EXECUTION_ROUTE_NAME, MEASURE_ROUTE_NAME, OVERVIEW_ROUTE_NAME } from '../constants'
import { executionInProgress, executionItem, ITEM_LABELS, SEMI_ITEM, NOW, page, PENDING_ITEM } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn } from '../test-support/test-utils'
import type { Execution, ExecutionItem } from '../types'
import MeasureItemCard from '../components/MeasureItemCard.vue'
import MeasureView from './MeasureView.vue'

const SELF = { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza' }
const CARLA = { id: '3d4e5f60-7182-4c9d-8e1f-2a3b4c5d6e7f', name: 'Carla Lima' }
const MINE = executionInProgress({ responsible: SELF })
const GROUP = MINE.groups[1]!
/** The group of the route complete, so the card can be sent. */
const withCompleteGroup = () =>
  executionInProgress({ responsible: SELF, groups: MINE.groups.map((group) => (group.id === GROUP.id ? { ...group, counted: group.total } : group)) })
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

async function mountView(execution: Execution, items: ExecutionItem[] | null = [executionItem(), PENDING_ITEM], role: Role = 'stockist', query = '', wholeCount: ExecutionItem[] = items ?? []) {
  signIn(role)
  vi.spyOn(stockCountService, 'getExecution').mockResolvedValue(execution)
  // null: the test brings its own server()
  if (items) vi.spyOn(stockCountService, 'listExecutionItems').mockResolvedValue(page(items))
  vi.spyOn(stockCountService, 'listAllExecutionItems').mockResolvedValue(wholeCount)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/execucoes/:executionId', name: EXECUTION_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/execucoes/:executionId/grupos/:groupId', name: MEASURE_ROUTE_NAME, component: MeasureView },
    ],
  })
  await router.push(`/contagem/execucoes/${execution.id}/grupos/${GROUP.id}${query}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    {
      attachTo: document.body,
      // The same staleTime of the app: a list already read is not asked again for 30 s
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 30_000 } } }) }]] },
    },
  )
  await flushPromises()
}

const lastQuery = () => vi.mocked(stockCountService.listExecutionItems).mock.lastCall![1]
const inputs = () => wrapper!.findAllComponents(BaseDecimalInput)

/** A small server: each tab answers with what is saved at the moment it is asked. */
function server() {
  let items = [executionItem(), PENDING_ITEM]
  vi.spyOn(stockCountService, 'listExecutionItems').mockImplementation(async (_id, query) => page(items.filter((item) => !query.status || item.status === query.status)))
  vi.spyOn(stockCountService, 'saveMeasurements').mockImplementation(async (_id, itemId, body) => {
    const saved: ExecutionItem = { ...items.find((item) => item.id === itemId)!, status: 'counted', total: '2.000', version: body.version + 1 }
    items = items.map((item) => (item.id === itemId ? saved : item))
    return saved
  })
}
const names = () => wrapper!.findAll('[data-part="measure-item"]').map((node) => node.attributes('aria-label'))
async function openTab(tab: string) {
  wrapper!.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', tab)
  await flushPromises()
}
async function measure(item: ExecutionItem) {
  const card = wrapper!.findAllComponents(MeasureItemCard).find((node) => node.props('item').id === item.id)!
  card.findAllComponents(BaseDecimalInput)[0]!.vm.$emit('update:modelValue', '2')
  await flushPromises()
}
async function saveNow() {
  await vi.advanceTimersByTimeAsync(600)
  await flushPromises()
}
const FLOUR = PENDING_ITEM.item.name

describe('MeasureView', () => {
  it('reads the tab and the search from the URL, with the totals of the group in the tabs', async () => {
    // Stock-Count 10 · case 39
    await mountView(MINE, [executionItem(), PENDING_ITEM], 'stockist', '?aba=pendentes&busca=cerv')

    expect(wrapper!.get('h1').text()).toBe(GROUP.name)
    expect(lastQuery()).toEqual({ groupId: GROUP.id, status: 'pending', search: 'cerv', page: 1, pageSize: 50 })
    expect(wrapper!.getComponent(BaseSegmentedControl).props('options').map((option: { label: string }) => option.label)).toEqual([
      'Todos (6)',
      'Pendentes (4)',
      'Contados (2)',
    ])

    wrapper!.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'counted')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ aba: 'contados', busca: 'cerv' })
    expect(lastQuery()).toMatchObject({ status: 'counted' })

    wrapper!.findAllComponents(BaseInput).find((input) => input.find('input').attributes('aria-label') === 'Buscar itens')!.vm.$emit('update:modelValue', 'farinha')
    await vi.advanceTimersByTimeAsync(300)
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ aba: 'contados', busca: 'farinha' })
  })

  it('puts the tabs and the search together at the top of the card of the items (Stock-Count 14 · item 8)', async () => {
    await mountView(MINE, [executionItem(), PENDING_ITEM])

    const card = wrapper!.get('[data-part="items-card"]')
    const toolbar = card.get('[data-part="items-toolbar"]')
    // The tabs of the option B2: the neutral segmented control, then the search
    expect(toolbar.findComponent(BaseSegmentedControl).props('tone')).toBe('neutral')
    const search = toolbar.findAllComponents(BaseInput).find((input: VueWrapper) => input.find('input').attributes('aria-label') === 'Buscar itens')!
    // The search takes all the room left in the row, after the tabs
    expect(search.classes()).toEqual(expect.arrayContaining(['w-full', 'min-w-0', 'md:flex-1']))
    // The items stay as they were, inside the same card, under the bar
    const items = card.findAll('[data-part="measure-item"]')
    expect(items).toHaveLength(2)
    expect(toolbar.element.compareDocumentPosition(items[0]!.element) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })

  it('shows the empty pending tab and goes back to every item', async () => {
    // Stock-Count 10 · case 40
    await mountView(MINE, [], 'stockist', '?aba=pendentes')

    expect(wrapper!.text()).toContain('Nenhum item pendente')
    expect(wrapper!.text()).toContain('Todos os itens deste grupo já foram contados.')
    await wrapper!.findAll('button').find((node) => node.text() === 'Ver todos os itens')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('changes the total at once, then shows the one of the server', async () => {
    // Stock-Count 10 · case 41
    vi.spyOn(stockCountService, 'saveMeasurements').mockResolvedValue(executionItem({ version: 4, total: '43.000' }))
    vi.spyOn(stockCountService, 'getExecution').mockResolvedValue(MINE)
    await mountView(MINE)
    const total = () => wrapper!.findAll('[data-part="total"]')[0]!.text()

    inputs()[1]!.vm.$emit('update:modelValue', '7')
    await flushPromises()
    expect(total()).toBe('43 un')
    // The page keeps "Salvo às" at the top (E05n header); the row loses it (Stock-Count 32 §10.8)
    expect(wrapper!.get('[data-part="save-indicator"]').text()).toBe('Salvo às 07:48')

    await vi.advanceTimersByTimeAsync(600)
    await flushPromises()
    expect(stockCountService.saveMeasurements).toHaveBeenCalledTimes(1)
    expect(total()).toBe('43 un')
    expect(wrapper!.get('[data-part="save-indicator"]').text()).toBe('Salvo às 10:00')
  })

  it('asks before leaving with a measurement not saved', async () => {
    // Stock-Count 10 · case 42
    await mountView(MINE)

    inputs()[2]!.vm.$emit('update:modelValue', null)
    inputs()[1]!.vm.$emit('update:modelValue', '7')
    await flushPromises()
    await router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: MINE.id } })
    await flushPromises()

    expect(router.currentRoute.value.name).toBe(MEASURE_ROUTE_NAME)
    expect(document.body.textContent).toContain('Há medições que ainda não foram salvas. Sair mesmo assim?')
  })

  it('disables the fields of someone who is not the responsible of the card, with the banner and the way out', async () => {
    // Stock-Count 56 · cases 14 and 15
    const other = executionInProgress({ responsible: SELF, groups: MINE.groups.map((group) => (group.id === GROUP.id ? { ...group, responsible: CARLA } : group)) })
    await mountView(other)

    expect(inputs().every((input) => input.props('disabled'))).toBe(true)
    expect(wrapper!.get('[data-part="card-banner"]').text()).toBe('Este grupo é de Carla Lima. Só o responsável mede. Peça ao administrador para atribuí-lo a você.')
    expect(wrapper!.find('[data-part="status-banner"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="submit-card"]').exists()).toBe(false)
    wrapper!.unmount()

    // The admin can assume the card
    const assign = vi.spyOn(stockCountService, 'assignCard').mockResolvedValue(MINE)
    await mountView(other, [executionItem(), PENDING_ITEM], 'admin')
    expect(wrapper!.get('[data-part="card-banner"]').text()).toContain('Este grupo é de Carla Lima. Só o responsável mede.')
    expect(inputs().every((input) => input.props('disabled'))).toBe(true)
    await wrapper!.findAll('button').find((node) => node.text() === 'Assumir grupo')!.trigger('click')
    await flushPromises()
    expect(assign).toHaveBeenCalledWith(other.id, GROUP.id, SELF.id)
    expect(wrapper!.text()).toContain(`Você assumiu o grupo ${GROUP.name}.`)
  })

  it('lets the responsible of the card measure even when the count is of another person', async () => {
    // Stock-Count 56 · case 13
    await mountView(executionInProgress({ groups: MINE.groups.map((group) => (group.id === GROUP.id ? { ...group, responsible: SELF } : group)) }))

    expect(inputs().some((input) => !input.props('disabled'))).toBe(true)
    expect(wrapper!.find('[data-part="card-banner"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="status-banner"]').exists()).toBe(false)
  })

  it('reads a card already sent, with the info banner, and says it was from a count before the cards', async () => {
    // Stock-Count 56 · cases 16 and 17
    const sent = executionInProgress({
      responsible: SELF,
      groups: MINE.groups.map((group) => (group.id === GROUP.id ? { ...group, submitted_at: '2026-11-24T13:30:00Z', submitted_by_name: 'Rafael Souza' } : group)),
    })
    await mountView(sent)
    expect(inputs().every((input) => input.props('disabled'))).toBe(true)
    expect(wrapper!.get('[data-part="card-banner"]').text()).toContain('Enviado por Rafael Souza')
    await wrapper!.get('[data-part="toggle-details"]').trigger('click')
    expect(wrapper!.getComponent(BaseProgress).props('tone')).toBe('success')
    expect(wrapper!.get('[data-part="card-banner"]').text()).toContain('O grupo está só para leitura. Para corrigir, reabra o grupo.')
    expect(wrapper!.find('[data-part="submit-card"]').exists()).toBe(false)
    wrapper!.unmount()

    const old = executionInProgress({ responsible: SELF, groups: MINE.groups.map((group) => (group.id === GROUP.id ? { ...group, responsible: null } : group)) })
    await mountView(old)
    expect(inputs().every((input) => input.props('disabled'))).toBe(true)
    expect(wrapper!.get('[data-part="card-banner"]').text()).toBe('Sem responsável gravado. Este grupo é de uma contagem anterior à divisão por responsável.')
  })

  it('sends the card from the foot: the dialog, the call and the way back to the progress with the notice', async () => {
    // Stock-Count 56 · case 18
    const submit = vi.spyOn(stockCountService, 'submitCard').mockResolvedValue(MINE)
    await mountView(withCompleteGroup())

    await wrapper!.get('[data-part="submit-card"]').trigger('click')
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain(`Enviar o grupo ${GROUP.name}?`)
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Enviar grupo')!.click()
    await flushPromises()
    expect(submit).toHaveBeenCalledWith(MINE.id, GROUP.id)
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
    expect(router.options.history.state.notice).toBe(`Grupo ${GROUP.name} enviado.`)
  })

  it('names the pending items instead of sending a card that is not complete', async () => {
    // Stock-Count 56 · case 19
    const submit = vi.spyOn(stockCountService, 'submitCard')
    await mountView(MINE)

    await wrapper!.get('[data-part="submit-card"]').trigger('click')
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Ainda há insumos sem medição neste grupo')
    const scrolled = vi.spyOn(Element.prototype, 'scrollIntoView')
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Ver itens pendentes')!.click()
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ aba: 'pendentes' })
    // The router keeps the position on a filter of the count, so the screen goes to the list itself
    expect(scrolled.mock.contexts).toContain(wrapper!.get('[data-part="items-card"]').element)
  })

  it.each(['awaiting_validation', 'cancelled'] as const)('keeps a %s count read only', async (status) => {
    // Stock-Count 10 · case 44
    await mountView(executionInProgress({ responsible: SELF, status }))

    expect(inputs().every((input) => input.props('disabled'))).toBe(true)
    expect(wrapper!.text()).not.toContain('Adicionar medição')
  })

  it('never shows an expected balance in a blind count', async () => {
    // Stock-Count 10 · case 47
    await mountView(MINE)

    // Stock-Count 19: the blind notice says it is not shown
    const notice = wrapper!.get('[data-part="blind-notice"]').text()
    expect(notice).toBe('Contagem cega: o estoque atual não aparece. Cada etiqueta lida entra no insumo dela, de qualquer grupo.')
    expect(wrapper!.text().replace(notice, '').toLowerCase()).not.toContain('estoque atual')
    expect(wrapper!.find('[data-part="open-notice"]').exists()).toBe(false)
  })

  it('shows the labels of a semi-prepared item without any quantity in the blind count, and "Ler etiquetas"', async () => {
    // Stock-Count 19 · case 18
    vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue(ITEM_LABELS)
    await mountView(MINE, [executionItem(), { ...SEMI_ITEM, labels_read: 3 }])

    expect(wrapper!.get('[data-part="labels-heading"]').text()).toBe('3 etiquetas lidas')
    const card = wrapper!.findAll('[data-part="measure-item"]')[1]!
    expect(card.text()).not.toMatch(/esperado|saldo/i)
    expect(card.text()).not.toMatch(/\d+(,\d+)? kg/)
    await wrapper!.findAll('button').find((node) => node.text() === 'Ler etiquetas da contagem')!.trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Ler etiquetas')
  })

  it('keeps "Ler etiquetas da contagem" while a filter or a group hides the semi-prepared items of the count', async () => {
    // The reading is for the whole count: the button looks at every item, not at the page in view
    await mountView(MINE, [executionItem()], 'stockist', '', [executionItem(), { ...SEMI_ITEM, labels_read: 0 }])
    expect(wrapper!.findAll('button').some((node) => node.text() === 'Ler etiquetas da contagem')).toBe(true)
  })

  it('has no "Ler etiquetas da contagem" when no item of the count is semi-prepared', async () => {
    await mountView(MINE, [executionItem()])
    expect(wrapper!.findAll('button').some((node) => node.text() === 'Ler etiquetas da contagem')).toBe(false)
  })

  it('shows the open notice and the expected balance in an open count', async () => {
    await mountView(executionInProgress({ responsible: SELF, modality: 'open' }), [{ ...executionItem(), expected: '48.000' }])

    expect(wrapper!.get('[data-part="open-notice"]').text()).toContain('Contagem aberta: o estoque atual aparece em cada insumo.')
    expect(wrapper!.get('[data-part="expected"]').text()).toBe('Estoque atual: 48 un')
  })

  it('cannot remove the last measurement of a counted item: zero is the way', async () => {
    // Stock-Count 10 · case 48
    await mountView(MINE, [executionItem({ measurements: [executionItem().measurements[1]!], total: '5.000' })])

    const remove = wrapper!.findAllComponents(BaseIconButton).find((button) => button.props('label') === 'Remover medição')!
    expect(remove.props('disabled')).toBe(true)
  })
})

describe('MeasureView on tablets and phones (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())
  const card = () => wrapper!.get('[data-part="execution-card"]')
  const toggle = () => wrapper!.get('[data-part="toggle-details"]')

  it('folds the card to one line; "Mostrar detalhes" opens the cards (Figma 1881)', async () => {
    // Stock-Count 13 · case 20; the strip of the Figma on every width (pending item 9)
    mockScreenWidth(768)
    await mountView(executionInProgress())

    const strip = wrapper!.get('[data-part="execution-strip"]')
    expect(strip.text()).toContain('Contagem')
    expect(strip.text()).toContain('Contagem cega')
    expect(strip.text()).toContain('insumos neste grupo')
    expect(wrapper!.find('[data-part="execution-card"] [data-part="modality"]').exists()).toBe(false)
    expect(toggle().attributes('aria-expanded')).toBe('false')
    expect(toggle().text()).toBe('Mostrar detalhes')
    expect(document.getElementById(toggle().attributes('aria-controls')!)).not.toBeNull()

    await toggle().trigger('click')
    expect(wrapper!.find('[data-part="execution-strip"]').exists()).toBe(false)
    expect(card().find('[data-part="responsible"]').exists()).toBe(true)
    expect(card().find('[data-part="group-progress"]').exists()).toBe(true)
    expect(card().get('[data-part="modality"]').text()).toBe('Cega')
    expect(card().get('[data-part="origin"]').text()).toBe('Contagem avulsa')
    expect(card().get('[data-part="instructions"]').text()).toContain('Contar primeiro a geladeira do salão.')
    expect(toggle().attributes('aria-expanded')).toBe('true')
    expect(toggle().text()).toBe('Ocultar detalhes')
  })

  it('says the code once in the strip of a count without a name, and the name after it for a named count', async () => {
    // Stock-Count 54 · case 23
    mockScreenWidth(768)
    await mountView(executionInProgress({ name: null, display_name: 'CT-0040', code: 'CT-0040' }))
    const old = wrapper!.get('[data-part="execution-strip"]').text()
    expect(old).toContain('CT-0040')
    expect(old.match(/CT-0040/g)).toHaveLength(1)
    wrapper!.unmount()
    document.body.innerHTML = ''

    await mountView(executionInProgress())
    expect(wrapper!.get('[data-part="execution-strip"]').text()).toContain('CT-0031, Câmara fria — sexta')
  })

  it('stacks the tabs over the search on a phone, the search on the whole width (Stock-Count 14 · item 8)', async () => {
    mockScreenWidth(390)
    await mountView(executionInProgress())

    const toolbar = wrapper!.get('[data-part="items-toolbar"]')
    expect(toolbar.classes()).toEqual(expect.arrayContaining(['flex-col', 'md:flex-row']))
    const search = toolbar.findAllComponents(BaseInput).find((input: VueWrapper) => input.find('input').attributes('aria-label') === 'Buscar itens')!
    expect(search.classes()).toContain('w-full')
    // No regression of Stock-Count 13: the save bar and the folded card stay
    expect(wrapper!.find('[data-part="save-bar"]').exists()).toBe(true)
    expect(wrapper!.find('[data-part="toggle-details"]').exists()).toBe(true)
  })

  it('fits the three tabs in the width of a phone, with no sideways scroll that hides "Contados"', async () => {
    // Responsive review 2026-12-14: "Contados" was cut off at 390 px and "Pendentes" at 320 px
    mockScreenWidth(390)
    await mountView(executionInProgress())

    const tabs = wrapper!.get('[data-part="items-toolbar"] [role="radiogroup"]')
    expect(tabs.classes()).toContain('w-full')
    expect(tabs.element.closest('.overflow-x-auto')).toBeNull()
    expect(tabs.findAll('[role="radio"]')).toHaveLength(3)
  })

  it('keeps the tabs at their own width on a desktop', async () => {
    // Responsive review 2026-12-14
    mockScreenWidth(1280)
    await mountView(executionInProgress())

    const tabs = wrapper!.get('[data-part="items-toolbar"] [role="radiogroup"]')
    expect(tabs.classes()).toContain('w-max')
    expect(tabs.classes()).not.toContain('w-full')
  })

  it('keeps the save state in a bar fixed at the top on a phone', async () => {
    // Stock-Count 13 · case 21
    mockScreenWidth(390)
    await mountView(executionInProgress())

    const bar = wrapper!.get('[data-part="save-bar"]')
    expect(bar.classes()).toEqual(expect.arrayContaining(['sticky', 'top-16']))
    expect(bar.find('[data-part="save-indicator"]').exists()).toBe(true)
    expect(wrapper!.get('header').find('[data-part="save-indicator"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="toggle-details"]').exists()).toBe(true)
  })

  it('keeps the save state in the header and the folded strip on a desktop', async () => {
    // Stock-Count 13 · case 21
    mockScreenWidth(1280)
    await mountView(executionInProgress())

    expect(wrapper!.find('[data-part="save-bar"]').exists()).toBe(false)
    expect(wrapper!.get('header').find('[data-part="save-indicator"]').exists()).toBe(true)
    // The folded strip of the Figma on a desktop too (pending item 9)
    expect(wrapper!.find('[data-part="execution-strip"]').exists()).toBe(true)
    expect(wrapper!.find('[data-part="toggle-details"]').exists()).toBe(true)
  })
})

describe('MeasureView · the foot of the group (Stock-Count 41)', () => {
  const withGroups = (counts: Array<{ counted: number; excluded?: number }>, positions = [1, 2, 3]) =>
    executionInProgress({
      responsible: SELF,
      groups: MINE.groups.map((group, index) => ({ ...group, position: positions[index]!, total: 6, counted: counts[index]!.counted, excluded: counts[index]!.excluded ?? 0 })),
    })
  const next = () => wrapper!.get('[data-part="next-group"]')
  const back = () => wrapper!.findAll('button').filter((button) => button.text() === 'Voltar ao progresso')

  it('keeps "Próximo grupo" closed while the group has pending items, and says how many are left', async () => {
    // case 40
    await mountView(withGroups([{ counted: 6 }, { counted: 2 }, { counted: 0 }]))

    expect(next().text()).toBe('Próximo grupo')
    expect(next().attributes('disabled')).toBeDefined()
    expect(wrapper!.get('[data-part="group-missing"]').text()).toBe('4 itens pendentes para concluir este grupo.')
    expect(back()).toHaveLength(1)
  })

  it('opens "Próximo grupo" when every item is counted or excluded, and goes to the group that follows', async () => {
    // case 41
    const execution = withGroups([{ counted: 6 }, { counted: 5, excluded: 1 }, { counted: 0 }])
    await mountView(execution)

    expect(next().attributes('disabled')).toBeUndefined()
    expect(wrapper!.find('[data-part="group-missing"]').exists()).toBe(false)
    expect(next().attributes('title')).toBe(execution.groups[2]!.name)
    // the name is also the description of the button, for screen readers
    expect(document.getElementById(next().attributes('aria-describedby')!)!.textContent).toBe(`Próximo grupo: ${execution.groups[2]!.name}`)

    await next().trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(MEASURE_ROUTE_NAME)
    expect(router.currentRoute.value.params).toEqual({ executionId: execution.id, groupId: execution.groups[2]!.id })
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('takes the order of the position, not the order of the list', async () => {
    // case 42
    const execution = withGroups([{ counted: 6 }, { counted: 6 }, { counted: 0 }], [3, 1, 2])
    await mountView(execution)

    // GROUP is the second of the list, at position 1: the next one is the third of the list (position 2)
    await next().trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.params.groupId).toBe(execution.groups[2]!.id)
  })

  it('goes back to the progress with the secondary button', async () => {
    // case 43
    const execution = withGroups([{ counted: 6 }, { counted: 6 }, { counted: 0 }])
    await mountView(execution)

    await back()[0]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
  })

  it('in the last group the way back is the only action, primary once the group is done', async () => {
    // case 44
    await mountView(withGroups([{ counted: 6 }, { counted: 2 }, { counted: 0 }], [1, 3, 2]))
    expect(wrapper!.find('[data-part="next-group"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="back-to-progress"]').exists()).toBe(false)
    expect(back()).toHaveLength(1)
    wrapper!.unmount()

    // Done, the card of the user is sent from the foot (Stock-Count 56): "Voltar ao progresso" stays beside it
    await mountView(withGroups([{ counted: 6 }, { counted: 6 }, { counted: 0 }], [1, 3, 2]))
    expect(wrapper!.find('[data-part="next-group"]').exists()).toBe(false)
    expect(back()).toHaveLength(1)
    expect(wrapper!.get('[data-part="submit-card"]').text()).toBe('Enviar grupo')
    wrapper!.unmount()

    // Someone else's card (or sent): the way back is the primary action as before
    await mountView(
      executionInProgress({
        responsible: SELF,
        groups: withGroups([{ counted: 6 }, { counted: 6 }, { counted: 0 }], [1, 3, 2]).groups.map((group) => ({ ...group, responsible: CARLA })),
      }),
    )
    expect(wrapper!.find('[data-part="next-group"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="back-to-progress"]').text()).toBe('Voltar ao progresso')
  })

  it('does not close the next group on a count that cannot be edited here', async () => {
    // case 45
    await mountView(executionInProgress(), [executionItem(), PENDING_ITEM], 'admin')

    expect(next().attributes('disabled')).toBeUndefined()
    expect(wrapper!.find('[data-part="group-missing"]').exists()).toBe(false)
  })

  it('asks before leaving for the next group with a measurement not saved', async () => {
    // case 46
    const execution = withGroups([{ counted: 6 }, { counted: 6 }, { counted: 0 }])
    await mountView(execution)

    inputs()[2]!.vm.$emit('update:modelValue', null)
    inputs()[1]!.vm.$emit('update:modelValue', '7')
    await flushPromises()
    await next().trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.params.groupId).toBe(execution.groups[1]!.id)
    expect(document.body.textContent).toContain('Há medições que ainda não foram salvas')
  })
})

// Stock-Count 10, Revisão 9: the tabs follow what was saved
describe('MeasureView · the status tabs', () => {
  it('keeps the measured item while the person types, and drops it on the way back to "Pendentes"', async () => {
    server()
    await mountView(MINE, null, 'stockist', '?aba=pendentes')

    await measure(PENDING_ITEM)
    const reads = vi.mocked(stockCountService.listExecutionItems).mock.calls.length
    await saveNow()
    expect(names()).toEqual([FLOUR])
    expect(vi.mocked(stockCountService.listExecutionItems).mock.calls).toHaveLength(reads)

    await openTab('all')
    await openTab('pending')
    expect(names()).toEqual([])
  })

  it('shows the item just counted in a "Contados" already read', async () => {
    server()
    await mountView(MINE, null, 'stockist', '?aba=contados')
    await openTab('pending')

    await measure(PENDING_ITEM)
    await saveNow()
    await openTab('counted')
    expect(names()).toContain(FLOUR)
  })

  it('shows a skeleton, not the list of the other tab, while a tab loads', async () => {
    server()
    await mountView(MINE, null, 'stockist', '?aba=pendentes')
    vi.mocked(stockCountService.listExecutionItems).mockImplementation(() => new Promise(() => {}))

    await openTab('counted')
    expect(names()).toEqual([])
    expect(wrapper!.get('[data-part="items-card"]').find('[aria-busy="true"]').exists()).toBe(true)
  })

  it('brings the list and the counters up to date after a save of a card already gone', async () => {
    server()
    await mountView(MINE, null, 'stockist', '?aba=pendentes')
    const detail = vi.mocked(stockCountService.getExecution).mock.calls.length

    // The tab changes before the 600 ms: the card goes and sends on its way out
    await measure(PENDING_ITEM)
    await openTab('counted')
    await saveNow()

    expect(stockCountService.saveMeasurements).toHaveBeenCalledTimes(1)
    expect(names()).toContain(FLOUR)
    expect(vi.mocked(stockCountService.getExecution).mock.calls.length).toBeGreaterThan(detail)
  })

  it('does not bring the old list back after leaving the screen with a measured item on it', async () => {
    server()
    await mountView(MINE, null, 'stockist', '?aba=pendentes')
    await measure(PENDING_ITEM)
    await saveNow()

    await router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: MINE.id } })
    await flushPromises()
    await router.push(`/contagem/execucoes/${MINE.id}/grupos/${GROUP.id}?aba=pendentes`)
    await flushPromises()
    expect(names()).toEqual([])
  })

  it('reopens a sent group: the dialog, the call and the fields editable again without reloading (Stock-Count 71 · cases 16 and 17)', async () => {
    const complete = withCompleteGroup()
    const sent = { ...complete, groups: complete.groups.map((group) => (group.id === GROUP.id ? { ...group, submitted_at: '2026-11-24T13:30:00Z', submitted_by_name: 'Rafael Souza' } : group)) }
    const reopen = vi.spyOn(stockCountService, 'reopenCard').mockResolvedValue(undefined)
    await mountView(sent)
    vi.mocked(stockCountService.getExecution).mockResolvedValue(complete)

    await wrapper!.get('[data-part="reopen-card"]').trigger('click')
    await flushPromises()
    expect(reopen).not.toHaveBeenCalled()
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Reabrir grupo')!.click()
    await flushPromises()

    expect(reopen).toHaveBeenCalledWith(sent.id, GROUP.id)
    expect(wrapper!.text()).toContain(`Grupo ${GROUP.name} reaberto.`)
    expect(inputs().some((input) => !input.props('disabled'))).toBe(true)
    expect(wrapper!.find('[data-part="reopen-card"]').exists()).toBe(false)
  })

  it('has no "Reabrir grupo" for another person nor after the finalization, and says what is left to do (Stock-Count 71 · cases 16 and 19)', async () => {
    const submitted = { submitted_at: '2026-11-24T13:30:00Z', submitted_by_name: 'Carla Lima' }
    const groups = MINE.groups.map((group) => (group.id === GROUP.id ? { ...group, ...submitted, responsible: CARLA } : group))
    await mountView(executionInProgress({ responsible: SELF, groups }))
    expect(wrapper!.find('[data-part="reopen-card"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="card-banner"]').text()).toContain('Para corrigir, Carla Lima ou o administrador pode reabrir o grupo.')
    wrapper!.unmount()

    await mountView(executionInProgress({ responsible: SELF, status: 'awaiting_validation', groups }), [executionItem()], 'admin')
    expect(wrapper!.find('[data-part="reopen-card"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="card-banner"]').text()).toContain('Para corrigir, o administrador pede a recontagem.')
  })

  describe('the measure mode of the phone (Stock-Count 70)', () => {
    const text = (node: Element | null | undefined) => node?.textContent?.trim()
    const modeButton = (label: string) => [...document.querySelectorAll<HTMLButtonElement>('body button')].filter((node) => text(node) === label || node.getAttribute('aria-label') === label).at(-1)!
    const press = async (...labels: string[]) => {
      for (const label of labels) {
        modeButton(label).click()
        await flushPromises()
      }
    }
    const screen = () => document.querySelector('[data-part="measure-mode"]')
    /** Two groups of this person with one item each; the server saves and sends. */
    function phoneServer() {
      let execution = executionInProgress({
        responsible: SELF,
        groups: MINE.groups.slice(0, 2).map((group) => ({ ...group, total: 1, counted: 0, excluded: 0 })),
      })
      let measured = { ...PENDING_ITEM }
      const patch = (id: string, change: object) => (execution = { ...execution, groups: execution.groups.map((group) => (group.id === id ? { ...group, ...change } : group)) })
      return {
        execution,
        install() {
          vi.mocked(stockCountService.getExecution).mockImplementation(async () => execution)
          vi.mocked(stockCountService.listAllExecutionItems).mockImplementation(async () => [measured])
          vi.spyOn(stockCountService, 'saveMeasurements').mockImplementation(async (_id, _item, body) => {
            measured = { ...measured, status: 'counted', total: '2.000', version: body.version + 1 }
            patch(GROUP.id, { counted: 1 })
            return measured
          })
          vi.spyOn(stockCountService, 'submitCard').mockImplementation(async (_id, cardId) => {
            patch(cardId, { submitted_at: NOW.toISOString(), submitted_by_name: SELF.name })
            return execution
          })
        },
      }
    }

    it('offers it only on a phone and in a group to measure', async () => {
      // Stock-Count 70 · case 14
      await mountView(MINE)
      expect(wrapper!.find('[data-part="measure-mode-entry"]').exists()).toBe(false)
      wrapper!.unmount()
      mockScreenWidth(390)
      await mountView(MINE, [SEMI_ITEM])
      // Right under the title, and the only strong button of the header (Revisão 2)
      const header = wrapper!.get('header')
      expect(header.findAll('button').map((node) => node.text())).toEqual(['Medir um por vez', 'Ler etiquetas da contagem'])
      expect(header.findAll('button')[1]!.classes()).not.toContain('bg-primary')
      wrapper!.unmount()
      await mountView(executionInProgress({ responsible: CARLA }))
      expect(wrapper!.find('[data-part="measure-mode-entry"]').exists()).toBe(false)
    })

    it('measures the group, sends it without leaving the mode and goes on to the next group', async () => {
      // Stock-Count 70 · case 14
      mockScreenWidth(390)
      const api = phoneServer()
      await mountView(api.execution)
      api.install()
      await press('Medir um por vez')
      expect(router.currentRoute.value.query).toEqual({ modo: 'medicao' })
      expect(screen()!.querySelector('h1')!.textContent).toBe(GROUP.name)
      expect(screen()!.querySelector('input, textarea, [contenteditable]')).toBeNull()

      await press('2', 'Próximo item')
      expect(stockCountService.saveMeasurements).toHaveBeenCalledWith(MINE.id, PENDING_ITEM.id, { version: 1, measurements: [{ quantity: '2', unit: 'kg' }] })
      expect(text(screen()!.querySelector('h2'))).toBe('Grupo finalizado')

      await press('Enviar grupo')
      ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => text(node) === 'Enviar grupo')!.click()
      await flushPromises()
      expect(stockCountService.submitCard).toHaveBeenCalledWith(MINE.id, GROUP.id)
      expect(router.currentRoute.value.name).toBe(MEASURE_ROUTE_NAME)
      expect(text(screen()!.querySelector('h2'))).toBe('Grupo enviado')

      await press('Próximo grupo')
      expect(router.currentRoute.value.params.groupId).toBe(MINE.groups[0]!.id)
      expect(router.currentRoute.value.query).toEqual({ modo: 'medicao' })
      expect(screen()!.querySelector('h1')!.textContent).toBe(MINE.groups[0]!.name)
    })

    it('says who has the group now when it is given to someone else, and asks before losing a measurement', async () => {
      // Stock-Count 70 · cases 13 and 14
      mockScreenWidth(390)
      await mountView(MINE, [PENDING_ITEM], 'stockist', '?modo=medicao')
      vi.spyOn(stockCountService, 'saveMeasurements').mockRejectedValue(new ApiError(0, 'NETWORK_ERROR', 'x'))
      await press('2', 'Próximo item')
      await press('Sair do modo medição')
      expect(document.body.textContent).toContain('Há medições que ainda não foram salvas. Sair mesmo assim?')
      await press('Continuar medindo')
      expect(screen()).not.toBeNull()

      vi.mocked(stockCountService.saveMeasurements).mockRejectedValue(new ApiError(403, 'CARD_NOT_YOURS', 'Este grupo é de outra pessoa.'))
      vi.mocked(stockCountService.getExecution).mockResolvedValue({ ...MINE, groups: MINE.groups.map((group) => ({ ...group, responsible: CARLA })) })
      await press('Ver o primeiro', 'Tentar de novo')
      expect(text(screen()!.querySelector('h2'))).toBe('Este grupo não está mais com você')
      expect(screen()!.textContent).toContain('Este grupo é de Carla Lima')
      expect(text(screen()!.querySelector('[data-part="lost"]'))).toBe('1 medição não foi salva.')
      await press('Sair do modo medição')
      expect(screen()).toBeNull()
    })
  })
})
