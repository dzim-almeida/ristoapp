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
import type { Item, ItemListEntry, Paginated, SalesStatus } from '../types'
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
    ...overrides,
  }
}

function page(items: ItemListEntry[], meta: Partial<Paginated<ItemListEntry>['meta']> = {}): Paginated<ItemListEntry> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: items.length, total_pages: 1, ...meta } }
}

let router: Router
let wrapper: VueWrapper | undefined

async function mountView(path = '/estoque', role: Role = 'admin', { sales = false } = {}) {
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
      { path: '/estoque/insumos/importar', name: 'estoque-importar-insumos', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
      ...(sales ? [{ path: '/vendas/novo', name: 'vendas-novo', component: { render: () => null } }] : []),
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

describe('stale balance notice (Inventory 26)', () => {
  const status = (overrides: Partial<SalesStatus> = {}): SalesStatus => ({
    posted_until: '2026-11-09',
    last_confirmed_at: '2026-11-10T09:12:00-03:00',
    rhythm: 'weekly',
    today: '2026-11-18',
    days_behind: 9,
    overdue: true,
    ...overrides,
  })
  const reminder = () => wrapper!.find('[data-part="stale-reminder"]')
  const marker = () => wrapper!.find('th [data-part="stale-marker"]')

  beforeEach(() => {
    vi.spyOn(inventoryService, 'listItems').mockResolvedValue(page([item(1)]))
    vi.spyOn(inventoryService, 'getSalesStatus').mockResolvedValue(status())
  })

  it('reminds the admin, with "Lançar vendas", and marks the balance', async () => {
    // Inventory 26 · case 11
    await mountView('/estoque', 'admin', { sales: true })
    expect(reminder().get('[data-part="title"]').text()).toBe('Última venda lançada há 9 dias')
    expect(reminder().text()).toContain('As vendas estão lançadas até 09/11/2026. Até lá, o saldo do estoque pode estar desatualizado.')
    expect(reminder().get('[data-part="actions"]').text()).toBe('Lançar vendas')
    expect(marker().attributes('aria-label')).toBe('Vendas lançadas até 09/11 · há 9 dias')

    await reminder().get('[data-part="actions"] button').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('vendas-novo')
  })

  it('marks the balance for the stockist, without the reminder', async () => {
    // Inventory 26 · case 12
    await mountView('/estoque', 'stockist', { sales: true })
    expect(marker().exists()).toBe(true)
    expect(reminder().exists()).toBe(false)
  })

  it('has no reminder in time, and reminds the lack of any posting', async () => {
    // Inventory 26 · case 13
    vi.mocked(inventoryService.getSalesStatus).mockResolvedValue(status({ posted_until: '2026-11-17', days_behind: 1, overdue: false }))
    await mountView('/estoque', 'admin', { sales: true })
    expect(reminder().exists()).toBe(false)
    expect(marker().classes()).toContain('text-text-muted')
    wrapper!.unmount()

    vi.mocked(inventoryService.getSalesStatus).mockResolvedValue(status({ posted_until: null, last_confirmed_at: null, days_behind: null, overdue: false }))
    await mountView('/estoque', 'admin', { sales: true })
    expect(reminder().get('[data-part="title"]').text()).toBe('Nenhuma venda lançada ainda')
  })

  it('shows the cook nothing and never asks; without the sales route there is no button', async () => {
    // Inventory 26 · case 14
    await mountView('/estoque', 'cook')
    expect(inventoryService.getSalesStatus).not.toHaveBeenCalled()
    expect(reminder().exists()).toBe(false)
    expect(marker().exists()).toBe(false)
    wrapper!.unmount()

    await mountView('/estoque', 'admin')
    expect(reminder().exists()).toBe(true)
    expect(reminder().find('[data-part="actions"]').exists()).toBe(false)
  })
})

it('shows the pending limits alert and opens the pending inventory filter', async () => {
  vi.mocked(inventoryService.getSummary).mockResolvedValue({
    total_stock_value: '129.00',
    active_items: 1,
    below_minimum: 0,
    pending_limits: 1,
    active_categories: 1,
  })
  await mountView('/estoque?busca=outro')
  const alert = wrapper!.get('[data-part="pending-stock-limits"]')
  expect(alert.text()).toContain('Há 1 insumo com limites de estoque pendentes.')
  await alert.get('button').trigger('click')
  await flushPromises()
  expect(router.currentRoute.value.query).toEqual({ nivel: 'pending_limits' })
})
