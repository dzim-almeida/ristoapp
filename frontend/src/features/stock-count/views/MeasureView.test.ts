import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { BaseDecimalInput, BaseIconButton, BaseInput, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { EXECUTION_ROUTE_NAME, MEASURE_ROUTE_NAME, OVERVIEW_ROUTE_NAME } from '../constants'
import { executionInProgress, executionItem, ITEM_LABELS, SEMI_ITEM, NOW, page, PENDING_ITEM } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn } from '../test-support/test-utils'
import type { Execution, ExecutionItem } from '../types'
import MeasureView from './MeasureView.vue'

const SELF = { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza' }
const MINE = executionInProgress({ responsible: SELF })
const GROUP = MINE.groups[1]!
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
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(execution: Execution, items: ExecutionItem[] = [executionItem(), PENDING_ITEM], role: Role = 'stockist', query = '', wholeCount: ExecutionItem[] = items) {
  signIn(role)
  vi.spyOn(stockCountService, 'getExecution').mockResolvedValue(execution)
  vi.spyOn(stockCountService, 'listExecutionItems').mockResolvedValue(page(items))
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
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const lastQuery = () => vi.mocked(stockCountService.listExecutionItems).mock.lastCall![1]
const inputs = () => wrapper!.findAllComponents(BaseDecimalInput)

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

  it('disables the fields of someone who is not the responsible, with the banner', async () => {
    // Stock-Count 10 · case 43
    await mountView(executionInProgress())

    expect(inputs().every((input) => input.props('disabled'))).toBe(true)
    expect(wrapper!.get('[data-part="status-banner"]').text()).toContain('Você não é o responsável por esta contagem (Marcos Silva).')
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

    await mountView(withGroups([{ counted: 6 }, { counted: 6 }, { counted: 0 }], [1, 3, 2]))
    expect(wrapper!.find('[data-part="next-group"]').exists()).toBe(false)
    expect(back()).toHaveLength(1)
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
