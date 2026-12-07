import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { inventoryService, toListParams } from '../service'
import type { Item, ItemListEntry, Paginated } from '../types'
import InventoryView from './InventoryView.vue'

const CATEGORY_ID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'

function item(index: number, overrides: Partial<ItemListEntry> = {}): ItemListEntry {
  return {
    id: `3fa85f64-5717-4562-b3fc-2c963f66afa${index}`,
    name: `Insumo ${index}`,
    sku: null,
    category: { id: CATEGORY_ID, name: 'Secos', is_active: true },
    unit: 'kg',
    stock: '12.000',
    min_stock: '5.000',
    stock_level: 'ideal',
    average_cost: '10.7500',
    stock_value: '129.00',
    is_active: true,
    kind: 'raw',
    correction_factor: '1.00',
    is_resale: false,
    last_counted_at: null,
    ...overrides,
  }
}

function page(items: ItemListEntry[], meta: Partial<Paginated<ItemListEntry>['meta']> = {}): Paginated<ItemListEntry> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: items.length, total_pages: 1, ...meta } }
}

let router: Router
let wrapper: VueWrapper | undefined

async function mountView(path = '/estoque', role: Role = 'admin') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/producao/lotes', name: 'producao-lotes', component: { render: () => null } },
      { path: '/producao/lotes/:lotId', name: 'producao-lote', component: { render: () => null } },
      { path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } },
      { path: '/estoque/categorias', name: 'estoque-categorias', component: { render: () => null } },
      { path: '/estoque/insumos/novo', name: 'estoque-insumo-novo', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
      { path: '/contagem', name: 'contagem-visao-geral', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(InventoryView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(inventoryService, 'getSummary').mockResolvedValue({
    total_stock_value: '129.00',
    active_items: 1,
    below_minimum: 0,
    active_categories: 1,
  })
  vi.spyOn(inventoryService, 'listCategoryOptions').mockResolvedValue([{ id: CATEGORY_ID, name: 'Secos' }])
  vi.spyOn(inventoryService, 'getCountOverview').mockResolvedValue({ last_complete_count_at: new Date().toISOString() })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('InventoryView', () => {
  it('renders the header, cards, table and pagination', async () => {
    // case 42
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)], { total_items: 25, total_pages: 2 }))

    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Visão Geral de Estoque')
    expect(wrapper!.text()).toContain('Módulo de suprimentos')
    expect(wrapper!.text()).toContain('Saldo, valor e nível de estoque dos insumos do restaurante.')
    expect(wrapper!.findAll('[data-part="summary"] li')).toHaveLength(4)
    expect(wrapper!.find('tbody tr').text()).toContain('Insumo 1')
    expect(wrapper!.text()).toContain('Página 1 de 2')
  })

  it('shows a load error once, with dashes in the cards, and retries both', async () => {
    // case 43
    const listItems = vi.spyOn(inventoryService, 'listItems').mockRejectedValue(new Error('Falha'))
    const getSummary = vi.mocked(inventoryService.getSummary).mockRejectedValue(new Error('Falha'))

    await mountView()

    expect(wrapper!.findAll('h3').filter((title) => title.text() === 'Não foi possível carregar os insumos')).toHaveLength(1)
    expect(wrapper!.get('[data-part="summary"]').text()).toContain('—')
    listItems.mockClear()
    getSummary.mockClear()
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(listItems).toHaveBeenCalled()
    expect(getSummary).toHaveBeenCalled()
  })

  it('moves the focus to the table title when the deactivated item leaves the list', async () => {
    // case 44: only the "Ativos" filter drops it; with every status (the default since
    // revision 3) the item stays, muted
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))
    vi.spyOn(inventoryService, 'setItemStatus').mockResolvedValue({} as Item)
    await mountView('/estoque?status=active')

    await wrapper!.get('button[aria-label="Ações para Insumo 1"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const deactivate = [...document.querySelectorAll('[role="menuitem"]')].find((node) => node.textContent?.includes('Inativar'))
    ;(deactivate as HTMLElement).click()
    await flushPromises()
    const confirm = [...document.querySelectorAll('[role="alertdialog"] button')].find(
      (node) => node.textContent?.trim() === 'Inativar',
    )
    ;(confirm as HTMLElement).click()
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(document.activeElement?.id).toBe('inventory-items-title')
  })

  it('moves to the last page when the page asked is past the end', async () => {
    // case 21
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([], { page: 4, total_items: 50, total_pages: 3 }))

    await mountView('/estoque?pagina=4')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ pagina: '3' })
  })

  it('drops a category of the URL that is not an option anymore', async () => {
    // case 22
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([]))

    await mountView('/estoque?categoria=0f0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d70&nivel=low')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ nivel: 'low' })
  })

  it.each([
    ['admin', true],
    ['stockist', false],
    ['cook', false],
  ] as const)('shows the "Categorias" button to %s: %s', async (role, visible) => {
    // Inventory 06 · case 34
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))

    await mountView('/estoque', role)

    const button = wrapper!.findAll('[data-part="header-actions"] button').find((b) => b.text() === 'Categorias')
    expect(Boolean(button)).toBe(visible)
    if (button) {
      await button.trigger('click')
      await flushPromises()
      expect(router.currentRoute.value.fullPath).toBe('/estoque/categorias')
    }
  })

  it('shows the notice of the registration once and removes it from the history', async () => {
    // Inventory 07 · case 44
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))
    history.replaceState({ inventoryNotice: 'Milho em conserva foi cadastrado.' }, '')

    await mountView()

    expect(wrapper!.text()).toContain('Milho em conserva foi cadastrado.')
    expect(history.state.inventoryNotice).toBeUndefined()
  })

  it.each([
    ['admin', true],
    ['stockist', true],
    ['cook', false],
  ] as const)('shows "Novo Insumo" to %s: %s, also in the empty state', async (role, visible) => {
    // Inventory 07 · case 45
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([]))

    await mountView('/estoque', role)

    const header = wrapper!.findAll('[data-part="header-actions"] button').some((b) => b.text() === 'Novo Insumo')
    const empty = wrapper!.findAll('tbody button').some((b) => b.text() === 'Novo Insumo')
    expect([header, empty]).toEqual([visible, visible])
  })
})

describe('InventoryView kind selector (Inventory 13)', () => {
  it('asks the list and the cards of the chosen kind, from page 1', async () => {
    // case 16
    const list = vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))
    await mountView('/estoque?pagina=2')

    const radio = wrapper!.findAll('[role="radio"]').find((candidate) => candidate.text() === 'Insumo semi-preparado')!
    await radio.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ tipo: 'semi-preparado' })
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ kind: 'semi_prepared', page: 1 }))
    expect(inventoryService.getSummary).toHaveBeenLastCalledWith('semi_prepared')
  })
})

describe('InventoryView with the lots (Inventory 20)', () => {
  it('shows "Ver lotes" and the note only on the semi-prepared view, with the same columns', async () => {
    // cases 9 and 10
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))
    await mountView('/estoque')
    const columns = wrapper!.findAll('thead th').map((cell) => cell.text())
    expect(wrapper!.findAll('button').some((node) => node.text() === 'Ver lotes')).toBe(false)
    expect(wrapper!.find('[data-part="lots-note"]').exists()).toBe(false)
    wrapper!.unmount()

    await mountView('/estoque?tipo=semi-preparado')
    const verLotes = wrapper!.findAll('button').find((node) => node.text() === 'Ver lotes')!
    expect(wrapper!.get('[data-part="lots-note"]').text()).toContain('Semi-preparados têm lote e validade.')
    expect(wrapper!.findAll('thead th').map((cell) => cell.text())).toEqual(columns)
    await verLotes.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('producao-lotes')
  })

  it('shows nothing of the lots on the raw view', async () => {
    // case 9
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))
    await mountView('/estoque?tipo=bruto')
    expect(wrapper!.findAll('button').some((node) => node.text() === 'Ver lotes')).toBe(false)
  })
})

describe('InventoryView resale filter (Inventory 25)', () => {
  it('asks the API for the dashboard filters of the URL and shows the list', async () => {
    // Inventory 41 · case 6
    const list = vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1, { stock_level: 'low', stock: '2.000' })]))
    await mountView('/estoque?nivel=below_minimum_with_balance&status=active&custo=sem')

    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ level: 'below_minimum_with_balance', status: 'active', withoutCost: true, page: 1 }))
    expect(toListParams(list.mock.lastCall![0])).toMatchObject({ stock_level: 'below_minimum_with_balance', without_cost: true })
    expect(wrapper!.text()).toContain('Insumo 1')
  })

  it('says no item has a balance without cost when that filter finds nothing', async () => {
    // Inventory 41 · case 7
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([]))
    await mountView('/estoque?custo=sem')

    expect(wrapper!.text()).toContain('Nenhum insumo com saldo sem custo')
  })

  it('asks only the resale items, writes the URL and hides the filter on the semi-prepared view', async () => {
    // Inventory 25 · case 10
    const list = vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))
    await mountView()
    const resaleSelect = () =>
      wrapper!.findAllComponents(BaseSelect).find((component) => component.props('label') === 'Filtrar por revenda')

    resaleSelect()!.vm.$emit('update:modelValue', 'sim')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ revenda: 'sim' })
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ resale: 'sim', page: 1 }))
    expect(toListParams(list.mock.lastCall![0])).toMatchObject({ is_resale: true })

    await router.push('/estoque?tipo=semi-preparado')
    await flushPromises()
    expect(resaleSelect()).toBeUndefined()
  })
})

describe('last complete count (Inventory 32)', () => {
  const daysAgo = (days: number) => {
    const at = new Date()
    at.setDate(at.getDate() - days)
    return at.toISOString()
  }
  const banner = () => wrapper!.find('[data-part="last-count-banner"]')

  beforeEach(() => {
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))
  })

  it('shows the banner in amber past a week, in red past two, and with no count', async () => {
    // case 31
    vi.mocked(inventoryService.getCountOverview).mockResolvedValue({ last_complete_count_at: daysAgo(8) })
    await mountView()
    expect(banner().attributes('data-tone')).toBe('warning')
    expect(banner().get('[data-part="title"]').text()).toBe('Última contagem completa há 8 dias')
    expect(banner().text()).toContain('O bruto só baixa na contagem: até a próxima, o saldo dele é o da última contagem mais as compras.')
    wrapper!.unmount()

    vi.mocked(inventoryService.getCountOverview).mockResolvedValue({ last_complete_count_at: daysAgo(15) })
    await mountView()
    expect(banner().attributes('data-tone')).toBe('danger')
    wrapper!.unmount()

    vi.mocked(inventoryService.getCountOverview).mockResolvedValue({ last_complete_count_at: null })
    await mountView()
    expect(banner().get('[data-part="title"]').text()).toBe('Nenhuma contagem completa ainda')
  })

  it('has no banner within a week, on an error, nor for the cook', async () => {
    // case 31
    vi.mocked(inventoryService.getCountOverview).mockResolvedValue({ last_complete_count_at: daysAgo(3) })
    await mountView()
    expect(banner().exists()).toBe(false)
    wrapper!.unmount()

    vi.mocked(inventoryService.getCountOverview).mockRejectedValue(new Error('Falha'))
    await mountView()
    expect(banner().exists()).toBe(false)
    wrapper!.unmount()

    vi.mocked(inventoryService.getCountOverview).mockClear()
    await mountView('/estoque', 'cook')
    expect(inventoryService.getCountOverview).not.toHaveBeenCalled()
    expect(banner().exists()).toBe(false)
  })

  it('goes to the counts with "Ver contagens"', async () => {
    // case 32
    vi.mocked(inventoryService.getCountOverview).mockResolvedValue({ last_complete_count_at: null })
    await mountView()
    await banner().get('[data-part="actions"] button').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-visao-geral')
  })

  it('no longer shows the sales reminder', async () => {
    // case 33
    await mountView()
    expect(wrapper!.find('[data-part="stale-reminder"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="stale-marker"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="counted-ago"]').text()).toBe('ainda não contado')
  })
})

describe('"Declarar perda" leaves Estoque (Inventory 41, decision 159)', () => {
  it('does not offer "Declarar perda" for a raw item in the actions menu', async () => {
    // case 07 (Inventory 41 §16): the loss is the Perda of Movimentações, not a stock action
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))
    await mountView()

    await wrapper!.get('button[aria-label="Ações para Insumo 1"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const labels = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].map((node) => node.textContent?.trim())
    expect(labels).not.toContain('Declarar perda')
  })
})

describe('InventoryView for the cook (Inventory 41)', () => {
  const cookItem = {
    id: '3fa85f64-5717-4562-b3fc-2c963f66afa1',
    name: 'Tomate italiano',
    unit: 'kg',
    kind: 'raw',
    category: { id: '3fa85f64-5717-4562-b3fc-2c963f66afb1', name: 'Hortifrúti', is_active: true },
    is_active: true,
    is_resale: false,
    correction_factor: '1.00',
  } as const

  it('asks the cook list, with only name, unit and category, and no cards nor add button', async () => {
    // case 02 (Inventory 41 §16): decision 159 gives the cook the name, the unit and the category
    const cookList = vi
      .spyOn(inventoryService, 'listCookItems')
      .mockResolvedValue({ data: [cookItem], meta: { page: 1, page_size: 20, total_items: 1, total_pages: 1 } })
    const fullList = vi.spyOn(inventoryService, 'listItems')
    const summary = vi.spyOn(inventoryService, 'getSummary')
    await mountView('/estoque', 'cook')
    await flushPromises()

    expect(cookList).toHaveBeenCalled()
    expect(fullList).not.toHaveBeenCalled()
    expect(summary).not.toHaveBeenCalled()
    const headers = [...wrapper!.findAll('thead th')].map((th) => th.text().trim()).filter(Boolean)
    expect(headers).toEqual(['Insumo', 'Unidade', 'Categoria'])
    expect(wrapper!.text()).toContain('Tomate italiano')
    expect(wrapper!.text()).not.toContain('Novo Insumo')
    expect(wrapper!.text()).not.toContain('Saldo')
  })
})
