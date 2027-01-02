import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { MOVEMENTS_ONLY_DEACTIVATE } from '../constants'
import { itemSupplier } from '../components/item-suppliers.fixtures'
import { inventoryService } from '../service'
import type { GroupDetail, HistoryEntry, Item, ItemPackage } from '../types'
import ItemDetailView from './ItemDetailView.vue'

const SECOS = { id: 'd23fab43-c70f-473b-ac39-629e6694bb38', name: 'Secos' }

const GROUP = { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false }
const OTHER_GROUP = { id: '5a1e2d3c-4b5a-4c6d-8e7f-1a2b3c4d5e6f', name: 'Carnes', is_system: false }

function groupDetail(group: typeof GROUP, categories: { id: string; name: string; is_active: boolean }[]): GroupDetail {
  return {
    ...group,
    counts_in_cmv: true,
    category_count: categories.length,
    item_count: 0,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
    categories: categories.map((category) => ({ ...category, item_count: 0 })),
  }
}

const pkg = (id: string, name: string, overrides: Partial<ItemPackage> = {}): ItemPackage => ({
  id,
  name,
  factor: '1200.0000',
  factor_display: '1.200',
  is_active: true,
  in_use: false,
  ...overrides,
})

const LATA = pkg('11111111-1111-4111-8111-111111111111', 'Lata', { in_use: true })
const CAIXA = pkg('22222222-2222-4222-8222-222222222222', 'Caixa', { factor: '14400.0000', factor_display: '14.400' })
const SACO = pkg('33333333-3333-4333-8333-333333333333', 'Saco', { is_active: false, factor: '5000.0000', factor_display: '5.000' })

const ITEM: Item = {
  id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
  name: 'Milho em conserva',
  sku: 'PRD-00124',
  description: null,
  category: { ...SECOS, is_active: true },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'kg',
  base_unit: 'g',
  min_stock: '5.000',
  max_stock: '30.000',
  stock: '12.000',
  stock_level: 'ideal',
  average_cost: '10.7500',
  last_purchase_cost: '10.7500',
  stock_value: '129.00',
  is_active: true,
  is_newly_created: true,
  last_counted_at: null,
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  packages: [LATA, CAIXA, SACO],
  created_at: '2026-10-08T17:00:37Z',
  updated_at: '2026-10-08T17:00:37Z',
}

function apiError(status: number, code: string, message: string, field: string | null = null): AxiosError {
  const headers = new AxiosHeaders()
  return new AxiosError(message, 'ERR', undefined, undefined, {
    status,
    statusText: '',
    headers,
    config: { headers },
    data: { success: false, error: { code, message, field, details: [] } },
  })
}

function historyPage(count: number, total = count) {
  const data: HistoryEntry[] = Array.from({ length: count }, (_, index) => ({
    id: `00000000-0000-4000-8000-${String(index).padStart(12, '0')}`,
    entity_type: 'item',
    entity_id: ITEM.id,
    entity_name: ITEM.name,
    action: 'update',
    changes: { name: { from: `Nome ${index}`, to: ITEM.name } },
    actor_name: 'Rafael Souza',
    created_at: '2026-10-08T17:00:37Z',
  }))
  return { data, meta: { page: 1, page_size: 10, total_items: total, total_pages: Math.ceil(total / 10) } }
}

let wrapper: VueWrapper | undefined
let router: Router
let client: QueryClient

async function mountView(role: Role = 'admin', itemId = ITEM.id) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/producao/lotes', name: 'producao-lotes', component: { render: () => null } },
      { path: '/producao/lotes/:lotId', name: 'producao-lote', component: { render: () => null } },
      { path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } },
      { path: '/estoque/grupos', name: 'estoque-grupos', component: { render: () => null } },
      { path: '/estoque/grupos/:groupId', name: 'estoque-grupo', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId/trocar-unidade', name: 'estoque-insumo-trocar-unidade', component: { render: () => null } },
      { path: '/acesso-negado', name: 'forbidden', component: { render: () => null } },
      { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: { render: () => null } },
      { path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } },
    ],
  })
  await router.push(`/estoque/insumos/${itemId}`)
  client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(
    // The id of the route, as in the app: the page stays when only the id changes
    { render: () => h(BaseTooltipProvider, () => h(ItemDetailView, { itemId: String(router.currentRoute.value.params.itemId ?? itemId) })) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] },
    },
  )
  await flushPromises()
}

const text = () => document.body.textContent ?? ''
const button = (label: string) => wrapper!.findAll('button').find((candidate) => candidate.text().includes(label))
/** A button of the open dialog (teleported to <body>), by its exact text. */
const bodyButton = (label: string) =>
  [...document.querySelectorAll<HTMLElement>('[role="dialog"] button, [role="alertdialog"] button')].find(
    (node) => node.textContent?.trim() === label,
  )!

async function openMenu() {
  await button('Ações')!.trigger('keydown', { key: 'Enter' })
  await new Promise((resolve) => setTimeout(resolve, 0))
  return [...document.querySelectorAll('[role="menuitem"]')].map((node) => node.textContent?.trim())
}

async function chooseMenu(label: string) {
  await openMenu()
  ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.includes(label))!.click()
  await flushPromises()
}

async function typeDecimal(name: string, value: string) {
  const input = document.querySelector<HTMLInputElement>(`input[name="${name}"]`)!
  input.dispatchEvent(new Event('focus'))
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

const select = (placeholder: string) =>
  wrapper!.findAllComponents(BaseSelect).find((component) => component.props('placeholder') === placeholder)!

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(inventoryService, 'getItem').mockResolvedValue(ITEM)
  vi.spyOn(inventoryService, 'getItemHistory').mockResolvedValue(historyPage(1))
  vi.spyOn(inventoryService, 'listGroupOptions').mockResolvedValue([GROUP, OTHER_GROUP])
  vi.spyOn(inventoryService, 'getGroup').mockImplementation(async (id) =>
    id === OTHER_GROUP.id ? groupDetail(OTHER_GROUP, []) : groupDetail(GROUP, [{ ...SECOS, is_active: true }]),
  )
  vi.spyOn(inventoryService, 'findSimilarItems').mockResolvedValue([])
  vi.spyOn(inventoryService, 'listItemLots').mockResolvedValue([])
  vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  history.replaceState(null, '')
  vi.restoreAllMocks()
})

describe('ItemDetailView', () => {
  it('shows a newly created item to an admin, with every applicable action', async () => {
    // case 14
    await mountView('admin')

    expect(wrapper!.get('h1').text()).toBe('Milho em conserva')
    // Inventory 20 case 1: a raw item has no lots block
    expect(wrapper!.find('[data-part="item-lots"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="support-line"]').text()).toBe('Geral · Secos · SKU PRD-00124')
    // Revision 3: the level left the cards for the header, beside the name
    expect(wrapper!.findAll('[data-part="item-summary"] > li')).toHaveLength(3)
    expect(wrapper!.get('[data-part="item-summary"]').text()).not.toContain('Nível')
    expect(wrapper!.get('header').text()).toContain('Ideal')
    expect(wrapper!.get('input[name="name"]').attributes()).not.toHaveProperty('readonly')
    expect(await openMenu()).toEqual(['Ajustar custo médio', 'Inativar insumo', 'Trocar unidade de medida', 'Excluir insumo'])
  })

  it('explains why an item with movements can only be deactivated', async () => {
    // case 15
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, is_newly_created: false })
    await mountView('admin')

    expect(await openMenu()).toEqual(['Ajustar custo médio', 'Inativar insumo', 'Trocar unidade de medida'])
    expect(text()).toContain(MOVEMENTS_ONLY_DEACTIVATE)
  })

  it('offers reactivating and deleting an inactive newly created item', async () => {
    // case 16
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, is_active: false })
    await mountView('admin')

    expect(wrapper!.get('header').text()).toContain('Inativo')
    expect(await openMenu()).toEqual(['Reativar insumo', 'Excluir insumo'])
  })

  it('shows the cook only name, unit, category and kind, without values nor actions', async () => {
    // case 17, changed by Inventory 41 §10.2: the cook no longer sees the form nor the history
    vi.spyOn(inventoryService, 'getCookItem').mockResolvedValue({
      id: ITEM.id,
      name: ITEM.name,
      unit: 'kg',
      kind: 'raw',
      category: { ...SECOS, is_active: true },
      group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
      is_active: true,
      is_resale: false,
      correction_factor: '1.00',
    })
    await mountView('cook')
    await flushPromises()

    expect(wrapper!.find('input[name="name"]').exists()).toBe(false)
    expect(button('Salvar alterações')).toBeUndefined()
    expect(button('Ações')).toBeUndefined()
    expect(wrapper!.text()).not.toContain('Histórico de alterações')
    expect(wrapper!.text()).toContain(ITEM.name)
  })

  it('shows no reservations, even with reserved_quantity in the answer', async () => {
    // Inventory 32 · case 35
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, reserved_quantity: '3.000', reservations: [] } as Item)
    await mountView('cook')

    expect(wrapper!.find('[data-part="reservations"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('Reservado')
    expect(wrapper!.text()).not.toContain('Livre')
  })

  it('shows the average cost and the stock limits section, with no rule to choose', async () => {
    // Inventory 10 · case 04
    await mountView('admin')

    const summary = wrapper!.get('[data-part="item-summary"]')
    expect(summary.text()).toContain('Custo médio')
    expect(summary.text()).toContain('R$ 10,75')
    expect(summary.text()).toContain('/ kg')
    expect(wrapper!.find('[data-field="valuationMethod"]').exists()).toBe(false)
    expect(wrapper!.text()).toContain('Limites de estoque')
    expect(wrapper!.text()).toContain('Mínimo e máximo usados no nível de estoque.')
    expect(wrapper!.text()).not.toContain('Regra de valoração')
  })

  it('shows the last purchase as information, or that there is none', async () => {
    // Inventory 10 · case 05
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, last_purchase_cost: '12.0000' })
    await mountView('admin')
    expect(wrapper!.get('[data-part="last-purchase"]').text()).toBe('Última compra: R$ 12,00 / kg')
    wrapper!.unmount()

    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, last_purchase_cost: null })
    await mountView('admin')
    expect(wrapper!.get('[data-part="last-purchase"]').text()).toBe('Última compra: sem compras')
  })

  it('hides the costs and the last purchase from the cook', async () => {
    // Inventory 10 · case 06, kept by Inventory 41 §10.2: the cook's detail has no R$ at all
    vi.spyOn(inventoryService, 'getCookItem').mockResolvedValue({
      id: ITEM.id,
      name: ITEM.name,
      unit: 'kg',
      kind: 'raw',
      category: { ...SECOS, is_active: true },
      group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
      is_active: true,
      is_resale: false,
      correction_factor: '1.00',
    })
    await mountView('cook')
    await flushPromises()

    expect(wrapper!.find('[data-part="last-purchase"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('R$')
  })

  it('shows "Insumo não encontrado" for a deleted item and for an invalid id', async () => {
    // case 19
    vi.mocked(inventoryService.getItem).mockRejectedValue(apiError(404, 'ITEM_NOT_FOUND', 'Insumo não encontrado.'))
    await mountView('admin')

    expect(wrapper!.get('h1').text()).toBe('Insumo não encontrado')
    expect(wrapper!.text()).toContain('Ele pode ter sido excluído.')
    expect(button('Voltar para Estoque')).toBeTruthy()
    wrapper!.unmount()
    wrapper = undefined

    vi.mocked(inventoryService.getItem).mockClear()
    await mountView('admin', 'abc')
    expect(wrapper!.get('h1').text()).toBe('Insumo não encontrado')
    expect(inventoryService.getItem).not.toHaveBeenCalled()
  })

  it('saves only the name and reloads the history', async () => {
    // case 20
    const update = vi.spyOn(inventoryService, 'updateItem').mockResolvedValue({ ...ITEM, name: 'Milho verde' })
    await mountView('admin')
    const historyCalls = vi.mocked(inventoryService.getItemHistory).mock.calls.length

    await wrapper!.get('input[name="name"]').setValue('Milho verde')
    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(update).toHaveBeenCalledWith(ITEM.id, { name: 'Milho verde' })
    expect(wrapper!.text()).toContain('Alterações salvas.')
    expect(vi.mocked(inventoryService.getItemHistory).mock.calls.length).toBeGreaterThan(historyCalls)
  })

  it('converts the range on kg → g and sends the three fields', async () => {
    // case 21
    const update = vi.spyOn(inventoryService, 'updateItem').mockResolvedValue({ ...ITEM, unit: 'g' })
    await mountView('admin')

    select('Escolha a unidade').vm.$emit('update:modelValue', 'g')
    await flushPromises()

    expect((wrapper!.get('input[name="minStock"]').element as HTMLInputElement).value).toBe('5.000')
    expect((wrapper!.get('input[name="maxStock"]').element as HTMLInputElement).value).toBe('30.000')
    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(update).toHaveBeenCalledWith(ITEM.id, { unit: 'g', min_stock: '5000.000', max_stock: '30000.000' })
  })

  it('puts a repeated name on the name field', async () => {
    // case 22
    vi.spyOn(inventoryService, 'updateItem').mockRejectedValue(
      apiError(409, 'ITEM_ALREADY_EXISTS', 'Já existe um insumo com este nome.', 'name'),
    )
    await mountView('admin')

    await wrapper!.get('input[name="name"]').setValue('Ervilha em conserva')
    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper!.get('[data-field="name"]').text()).toContain('Já existe um insumo com este nome.')
  })

  it('discards the changes back to the item', async () => {
    // case 23
    await mountView('admin')

    await wrapper!.get('input[name="name"]').setValue('Milho verde')
    expect(button('Descartar alterações')!.attributes()).not.toHaveProperty('disabled')
    await button('Descartar alterações')!.trigger('click')
    await flushPromises()

    expect((wrapper!.get('input[name="name"]').element as HTMLInputElement).value).toBe('Milho em conserva')
    expect(button('Descartar alterações')!.attributes()).toHaveProperty('disabled')
    expect(button('Salvar alterações')!.attributes()).toHaveProperty('disabled')
  })

  const groupSelect = () => select('Escolha o grupo')
  const categorySelect = () => wrapper!.get('[data-field="categoryId"]').findComponent(BaseSelect)

  it('keeps an inactive current category as the chosen option', async () => {
    // case 24; Inventory 49 · case 32
    const enlatados = { id: '44444444-4444-4444-8444-444444444444', name: 'Enlatados', is_active: false }
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, category: enlatados })
    vi.mocked(inventoryService.getGroup).mockResolvedValue(groupDetail(GROUP, [enlatados]))
    await mountView('admin')

    expect(categorySelect().props('modelValue')).toBe(enlatados.id)
    expect(categorySelect().props('options')).toContainEqual({ value: enlatados.id, label: 'Enlatados (inativa)' })
  })

  it('shows the group and the category of the item, and "Sem categoria" when there is none', async () => {
    // Inventory 49 · case 32
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, category: null })
    await mountView('admin')

    expect(groupSelect().props('modelValue')).toBe(GROUP.id)
    expect(categorySelect().props('modelValue')).toBeNull()
    expect(wrapper!.get('[data-part="support-line"]').text()).toBe('Geral · SKU PRD-00124')
  })

  it('sends group_id and category_id null when the group changes and the category does not follow', async () => {
    // Inventory 49 · case 33
    const update = vi.spyOn(inventoryService, 'updateItem').mockResolvedValue({ ...ITEM, group: OTHER_GROUP, category: null })
    await mountView('admin')

    groupSelect().vm.$emit('update:modelValue', OTHER_GROUP.id)
    await flushPromises()
    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(update).toHaveBeenCalledWith(ITEM.id, { group_id: OTHER_GROUP.id, category_id: null })
  })

  it('does not send the group when only another field changed', async () => {
    // Inventory 49 · case 33
    const update = vi.spyOn(inventoryService, 'updateItem').mockResolvedValue({ ...ITEM, name: 'Milho verde' })
    await mountView('admin')

    await wrapper!.get('input[name="name"]').setValue('Milho verde')
    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(update).toHaveBeenCalledWith(ITEM.id, { name: 'Milho verde' })
  })

  it('asks for similar names only after the name changes, without the item itself', async () => {
    // case 25
    await mountView('admin')
    await new Promise((resolve) => setTimeout(resolve, 350))
    expect(inventoryService.findSimilarItems).not.toHaveBeenCalled()

    await wrapper!.get('input[name="name"]').setValue('Milho verde')
    await new Promise((resolve) => setTimeout(resolve, 350))
    await flushPromises()

    expect(inventoryService.findSimilarItems).toHaveBeenCalledWith('Milho verde', expect.objectContaining({ excludeItemId: ITEM.id }))
  })

  it('shows the badges and actions of each package', async () => {
    // case 27
    await mountView('admin')

    const lines = wrapper!.findAll('[data-part="package-line"]')
    const [lata, caixa, saco] = lines
    expect(lata!.text()).toContain('Em uso')
    expect(lata!.find('button[aria-label="Excluir fardo Lata"]').exists()).toBe(false)
    expect(caixa!.find('button[aria-label="Excluir fardo Caixa"]').exists()).toBe(true)
    expect(caixa!.text()).toContain('Inativar')
    expect(saco!.text()).toContain('Inativa')
    expect(saco!.text()).toContain('Reativar')
    // Revision 4: one space between every word, no "·" before the "="
    expect(lata!.get('[data-part="package-conversion"]').text()).toBe('contém 1,2 kg = 1.200 g no estoque')
  })

  it('adds a package through the dialog', async () => {
    // case 28
    const create = vi.spyOn(inventoryService, 'createPackage').mockResolvedValue(ITEM)
    await mountView('admin')

    await button('Adicionar fardo')!.trigger('click')
    await flushPromises()
    const name = document.querySelector<HTMLInputElement>('[role="dialog"] input[name="name"]')!
    name.value = 'Fardo'
    name.dispatchEvent(new Event('input', { bubbles: true }))
    await typeDecimal('factorQuantity', '6')
    bodyButton('Salvar').click()
    await flushPromises()

    expect(create).toHaveBeenCalledWith(ITEM.id, { name: 'Fardo', factor: { quantity: '6.000', unit: 'kg' } })
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it('shows the saved minimum, maximum and package quantity in their fields', async () => {
    // Revision 5: the decimal fields of a saved item opened empty
    await mountView('admin')
    const shown = (name: string) => (document.querySelector(`input[name="${name}"]`) as HTMLInputElement).value

    expect(shown('minStock')).toBe('5')
    expect(shown('maxStock')).toBe('30')

    await wrapper!.get('button[aria-label="Editar fardo Lata"]').trigger('click')
    await flushPromises()
    expect(shown('factorQuantity')).toBe('1,2')
  })

  it('explains the new factor of a used package', async () => {
    // case 29
    const update = vi.spyOn(inventoryService, 'updatePackage').mockResolvedValue(ITEM)
    await mountView('admin')

    await wrapper!.get('button[aria-label="Editar fardo Lata"]').trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('O novo fator vale para os próximos lançamentos.')
    await typeDecimal('factorQuantity', '1,25')
    bodyButton('Salvar').click()
    await flushPromises()

    expect(update).toHaveBeenCalledWith(ITEM.id, LATA.id, { factor: { quantity: '1.250', unit: 'kg' } })
  })

  it('shows a repeated package name on the field and a used package on the dialog', async () => {
    // case 30
    vi.spyOn(inventoryService, 'createPackage').mockRejectedValue(
      apiError(409, 'PACKAGE_ALREADY_EXISTS', 'Este insumo já tem um fardo com este nome.', 'name'),
    )
    vi.spyOn(inventoryService, 'deletePackage').mockRejectedValue(
      apiError(409, 'PACKAGE_IN_USE', 'Este fardo já foi usado em lançamentos. Inative-o.'),
    )
    await mountView('admin')

    await button('Adicionar fardo')!.trigger('click')
    await flushPromises()
    const name = document.querySelector<HTMLInputElement>('[role="dialog"] input[name="name"]')!
    name.value = 'Fardo'
    name.dispatchEvent(new Event('input', { bubbles: true }))
    await typeDecimal('factorQuantity', '6')
    bodyButton('Salvar').click()
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('Este insumo já tem um fardo com este nome.')
    bodyButton('Cancelar').click()
    await flushPromises()

    const loads = vi.mocked(inventoryService.getItem).mock.calls.length
    await wrapper!.get('button[aria-label="Excluir fardo Caixa"]').trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('Excluir o fardo Caixa?')
    bodyButton('Excluir').click()
    await flushPromises()

    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('Este fardo já foi usado em lançamentos.')
    expect(vi.mocked(inventoryService.getItem).mock.calls.length).toBeGreaterThan(loads)
  })

  it('disables "Adicionar fardo" with 20 packages', async () => {
    // case 31
    const twenty = Array.from({ length: 20 }, (_, index) =>
      pkg(`55555555-5555-4555-8555-${String(index).padStart(12, '0')}`, `Fardo ${index}`),
    )
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, packages: twenty })
    await mountView('admin')

    expect(button('Adicionar fardo')!.attributes()).toHaveProperty('disabled')
  })

  it('deactivates after confirming and reactivates directly', async () => {
    // case 32
    const setStatus = vi
      .spyOn(inventoryService, 'setItemStatus')
      .mockResolvedValueOnce({ ...ITEM, is_active: false })
      .mockResolvedValueOnce(ITEM)
    await mountView('admin')

    await chooseMenu('Inativar insumo')
    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('Inativar Milho em conserva?')
    bodyButton('Inativar').click()
    await flushPromises()
    expect(setStatus).toHaveBeenLastCalledWith(ITEM.id, false)
    expect(wrapper!.text()).toContain('Milho em conserva foi inativado.')
    expect(wrapper!.get('header').text()).toContain('Inativo')

    await chooseMenu('Reativar insumo')
    expect(setStatus).toHaveBeenLastCalledWith(ITEM.id, true)
    expect(wrapper!.text()).toContain('Milho em conserva foi reativado.')
  })

  it('offers the change of unit to the admin, in an active raw item, with or without movements', async () => {
    // Inventory 64 · case 16
    const cases: [Role, Partial<Item>, boolean][] = [
      ['admin', { is_newly_created: false }, true],
      ['admin', { is_active: false }, false],
      ['stockist', { is_newly_created: false }, false],
    ]
    for (const [role, change, offered] of cases) {
      vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, ...change })
      await mountView(role)
      const menu = await openMenu()
      expect(menu.includes('Trocar unidade de medida')).toBe(offered)
      expect(text().includes('Para mudar de grandeza')).toBe(offered)
      wrapper!.unmount()
      document.body.innerHTML = ''
    }
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, kind: 'semi_prepared' })
    await mountView('admin')
    expect(button('Ações')).toBeUndefined()
  })

  it('only reads an item that was replaced, and leads to the new one', async () => {
    // Inventory 64 · case 15
    const replacedBy = { id: '77777777-7777-4777-8777-777777777777', name: 'Milho novo', unit: 'un' as const }
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, is_active: false, is_newly_created: false, replaced_by: replacedBy })
    await mountView('admin')

    const notice = wrapper!.get('[data-part="replaced-by"]')
    expect(notice.text()).toContain('Este insumo foi substituído por Milho novo (un) e fica só para consulta.')
    expect(wrapper!.get('input[name="name"]').attributes()).toHaveProperty('readonly')
    for (const label of ['Ações', 'Salvar alterações', 'Adicionar fardo', 'Vincular fornecedor']) expect(button(label)).toBeUndefined()
    expect(wrapper!.findAll('[data-part="history-entry"]')).toHaveLength(1)

    await button('Abrir Milho novo')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.params.itemId).toBe(replacedBy.id)
  })

  it('starts the form again when the item shown was replaced meanwhile', async () => {
    // Inventory 64 · found in the browser: the older name stayed in the field, "already used" by the new item
    await mountView('admin')
    const older = { ...ITEM, name: 'Milho (antigo, kg)', is_active: false, replaced_by: { id: LATA.id, name: ITEM.name, unit: 'un' as const } }
    vi.mocked(inventoryService.getItem).mockResolvedValue(older)
    await client.invalidateQueries()
    await flushPromises()
    expect(wrapper!.get<HTMLInputElement>('input[name="name"]').element.value).toBe('Milho (antigo, kg)')
  })

  it('leaves the notice behind when the link opens the other item', async () => {
    // Inventory 64 · found in the browser
    history.replaceState({ inventoryNotice: 'Unidade de Milho trocada para un.' }, '')
    const other = { id: '88888888-8888-4888-8888-888888888888', name: 'Milho (kg)', unit: 'kg' as const }
    vi.mocked(inventoryService.getItem).mockImplementation(async (id) => (id === other.id ? { ...ITEM, ...other } : { ...ITEM, replaces: other }))
    await mountView('admin')
    expect(text()).toContain('Unidade de Milho trocada para un.')
    await wrapper!.get('[data-part="replaces"] a').trigger('click')
    await flushPromises()
    expect(wrapper!.get('h1').text()).toBe('Milho (kg)')
    expect(text()).not.toContain('Unidade de Milho trocada para un.')
  })

  it('asks for the packages again on the new item, until there is one', async () => {
    // Inventory 64 · case 15
    const replaces = { id: '88888888-8888-4888-8888-888888888888', name: 'Milho (kg)', unit: 'kg' as const }
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, packages: [], replaces, previous_packages: ['Caixa', 'Lata'] })
    await mountView('stockist')

    expect(wrapper!.get('[data-part="replaces"]').text()).toBe('Substituiu Milho (kg)')
    expect(wrapper!.get('[data-part="lost-packages"]').text()).toContain('Os fardos não passaram para a unidade nova: Caixa e Lata.')
    await button('Cadastrar fardo')!.trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')).not.toBeNull()

    wrapper!.unmount()
    document.body.innerHTML = ''
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, replaces, previous_packages: [] })
    await mountView('admin')
    expect(wrapper!.find('[data-part="lost-packages"]').exists()).toBe(false)
  })

  it('Inventory 61 case 7: adjusting the cost is offered for an active item only', async () => {
    await mountView('stockist')
    expect(await openMenu()).toContain('Ajustar custo médio')
    wrapper!.unmount()
    document.body.innerHTML = ''

    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, is_active: false })
    await mountView('admin')
    expect(await openMenu()).not.toContain('Ajustar custo médio')
  })

  it('Inventory 61 case 8: an adjustment shows the notice and the new cost', async () => {
    const adjust = vi
      .spyOn(inventoryService, 'adjustCost')
      .mockResolvedValue({ ...ITEM, average_cost: '9.0000', stock_value: '108.00', is_newly_created: false })
    await mountView('admin')

    await chooseMenu('Ajustar custo médio')
    await typeDecimal('unit_cost', '9')
    const reason = document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Erro na nota de compra'
    reason.dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
    expect(document.querySelector('[data-part="preview"]')?.textContent).toContain('R$ 129,00 → R$ 108,00')
    bodyButton('Ajustar custo').click()
    await flushPromises()

    expect(adjust).toHaveBeenCalledWith(ITEM.id, { unit_cost: '9.0000', unit: 'kg', reason: 'Erro na nota de compra' })
    expect(wrapper!.text()).toContain('Custo médio ajustado para R$ 9,00 / kg.')
    expect(wrapper!.get('[data-part="item-summary"]').text()).toContain('R$ 108,00')
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it('deletes after confirming and goes back to the overview with the notice', async () => {
    // case 33
    const remove = vi.spyOn(inventoryService, 'deleteItem').mockResolvedValue()
    await mountView('admin')

    await chooseMenu('Excluir insumo')
    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('Excluir Milho em conserva?')
    bodyButton('Excluir').click()
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(remove).toHaveBeenCalledWith(ITEM.id)
    expect(router.currentRoute.value.name).toBe('estoque-visao-geral')
    expect(router.options.history.state.inventoryNotice).toBe('Milho em conserva foi excluído.')
  })

  it('explains a delete refused because the item got movements', async () => {
    // case 34
    vi.spyOn(inventoryService, 'deleteItem').mockRejectedValue(
      apiError(409, 'ITEM_NOT_NEWLY_CREATED', 'Este insumo já tem movimentações. Ele só pode ser inativado.'),
    )
    await mountView('admin')
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, is_newly_created: false })

    await chooseMenu('Excluir insumo')
    bodyButton('Excluir').click()
    await flushPromises()

    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('Este insumo já tem movimentações.')
    bodyButton('Cancelar').click()
    await flushPromises()
    expect(await openMenu()).toEqual(['Ajustar custo médio', 'Inativar insumo', 'Trocar unidade de medida'])
    expect(text()).toContain(MOVEMENTS_ONLY_DEACTIVATE)
  })

  it('pages the history ten entries at a time', async () => {
    // case 35
    vi.mocked(inventoryService.getItemHistory).mockResolvedValue(historyPage(10, 12))
    await mountView('admin')

    expect(wrapper!.findAll('[data-part="history-entry"]')).toHaveLength(10)
    const next = wrapper!.get('nav[aria-label="Paginação do histórico"]').findAll('button').find((candidate) => candidate.text() === '2')!
    await next.trigger('click')
    await flushPromises()

    expect(inventoryService.getItemHistory).toHaveBeenLastCalledWith(ITEM.id, 2)
  })
})

describe('ItemDetailView of a resale item (Inventory 25)', () => {
  it('shows the "Revenda" badge by the name', async () => {
    // Inventory 25 · case 11
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, is_resale: true })
    await mountView('admin')

    expect(wrapper!.get('header [data-part="resale"]').text()).toBe('Revenda')
  })

  it('saves only is_resale when the box is checked', async () => {
    // Inventory 25 · case 12
    const update = vi.spyOn(inventoryService, 'updateItem').mockResolvedValue({ ...ITEM, is_resale: true })
    await mountView('admin')
    expect(wrapper!.find('header [data-part="resale"]').exists()).toBe(false)

    await wrapper!.get('[data-field="isResale"] input[type="checkbox"]').setValue(true)
    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(update).toHaveBeenCalledWith(ITEM.id, { is_resale: true })
  })

  it('shows RESALE_NOT_ALLOWED under the box', async () => {
    // Inventory 25 · case 12
    vi.spyOn(inventoryService, 'updateItem').mockRejectedValue(
      apiError(422, 'RESALE_NOT_ALLOWED', 'Só insumos comprados podem ser itens de revenda.', 'is_resale'),
    )
    await mountView('admin')

    await wrapper!.get('[data-field="isResale"] input[type="checkbox"]').setValue(true)
    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper!.get('[data-field="isResale"]').text()).toContain('Só insumos comprados podem ser itens de revenda.')
  })
})

describe('ItemDetailView of a semi-prepared item (Inventory 13)', () => {
  const SEMI: Item = {
    ...ITEM,
    name: 'Molho Pomodoro',
    kind: 'semi_prepared',
    correction_factor: '1.00',
    is_resale: false,
    packages: [],
    is_newly_created: false,
    last_counted_at: null,
  }
  const RECIPE_ID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'
  const BY_ITEM = {
    recipe: { id: RECIPE_ID, code: 'REC-001', name: 'Molho Pomodoro', is_active: true },
    unit: 'kg' as const,
    cost_per_unit: '13.6400',
  }

  beforeEach(() => {
    vi.mocked(inventoryService.getItem).mockResolvedValue(SEMI)
    vi.spyOn(inventoryService, 'getRecipeByItem').mockResolvedValue(BY_ITEM)
  })

  it('locks the group and the category with the note of the recipe', async () => {
    // Inventory 49 · case 34
    await mountView('admin', SEMI.id)

    expect(select('Escolha o grupo').props('disabled')).toBe(true)
    expect(wrapper!.get('[data-field="categoryId"]').findComponent(BaseSelect).props('disabled')).toBe(true)
    expect(wrapper!.get('[data-part="locked-note"]').text()).toBe('Definido pela ficha técnica.')
  })

  it('hides the resale box', async () => {
    // Inventory 25 · D1
    await mountView('admin', SEMI.id)

    expect(wrapper!.find('[data-field="isResale"]').exists()).toBe(false)
  })

  it('locks the name with the hint and links to the recipe', async () => {
    // case 12
    await mountView('admin')

    const name = wrapper!.get('input[name="name"]')
    expect(name.attributes()).toHaveProperty('disabled')
    expect(wrapper!.get('[data-field="name"]').text()).toContain('Nome definido pela ficha técnica.')
    const link = wrapper!.findAll('a').find((anchor) => anchor.text() === 'Ver ficha técnica')!
    expect(link.attributes('href')).toBe(`/fichas-tecnicas/${RECIPE_ID}`)
  })

  it('shows the theoretical cost of the recipe under the average cost, not to the cook', async () => {
    // case 13
    await mountView('admin')
    expect(wrapper!.get('[data-part="theoretical-cost"]').text()).toBe('Custo teórico da ficha: R$ 13,64 / kg')
    // Inventory 21 · case 7: a semi-prepared item is never bought
    expect(wrapper!.find('[data-part="last-purchase"]').exists()).toBe(false)

    wrapper!.unmount()
    vi.mocked(inventoryService.getRecipeByItem).mockResolvedValue({ ...BY_ITEM, cost_per_unit: null })
    await mountView('cook')
    expect(wrapper!.find('[data-part="theoretical-cost"]').exists()).toBe(false)
  })

  it('has no actions menu and no packages, with the reason in their place', async () => {
    // cases 14 and 18
    await mountView('admin')

    expect(button('Ações')).toBeUndefined()
    // Inventory 20 case 1: the lots block only on a semi-prepared item
    expect(wrapper!.find('[data-part="item-lots"]').exists()).toBe(true)
    expect(button('Adicionar fardo')).toBeUndefined()
    expect(text()).toContain(
      'Insumos produzidos não têm fardos: a quantidade é controlada na unidade da ficha técnica.',
    )
  })

  it('hides the link when the recipe is not found, keeping the name locked', async () => {
    // case 09 on the page
    vi.mocked(inventoryService.getRecipeByItem).mockRejectedValue(apiError(404, 'RECIPE_NOT_FOUND', 'Ficha técnica não encontrada.'))
    await mountView('admin')

    expect(wrapper!.get('input[name="name"]').attributes()).toHaveProperty('disabled')
    expect(wrapper!.findAll('a').some((anchor) => anchor.text() === 'Ver ficha técnica')).toBe(false)
    expect(wrapper!.find('[data-part="theoretical-cost"]').exists()).toBe(false)
  })

  it('saves the correction factor without the name', async () => {
    // Inventory 13 §6.2, §6.3
    const update = vi.spyOn(inventoryService, 'updateItem').mockResolvedValue({ ...SEMI, correction_factor: '1.15' })
    await mountView('admin')

    await typeDecimal('correctionFactor', '1,15')
    button('Salvar alterações')!.element.click()
    await flushPromises()

    expect(update).toHaveBeenCalledWith(SEMI.id, { correction_factor: '1.15' })
  })
})

describe('ItemDetailView of an item that became semi-prepared (Inventory 13)', () => {
  it('shows the API message on the page and reloads the item', async () => {
    // Inventory 13 §6.4
    vi.spyOn(inventoryService, 'updateItem').mockRejectedValue(
      apiError(409, 'SEMI_PREPARED_MANAGED_BY_RECIPE', 'Este insumo é gerido pela ficha técnica.'),
    )
    await mountView('admin')
    const loads = vi.mocked(inventoryService.getItem).mock.calls.length

    await typeDecimal('correctionFactor', '1,15')
    button('Salvar alterações')!.element.click()
    await flushPromises()

    expect(text()).toContain('Este insumo é gerido pela ficha técnica.')
    expect(vi.mocked(inventoryService.getItem).mock.calls.length).toBeGreaterThan(loads)
  })
})

describe('ItemDetailView delete of an item in use (Inventory 13)', () => {
  it('shows the API message and offers to deactivate', async () => {
    // case 19
    vi.spyOn(inventoryService, 'deleteItem').mockRejectedValue(
      apiError(
        409,
        'ITEM_IN_USE',
        'Este insumo está em uso em fichas, compras, listas, grupos de contagem ou vendas e não pode ser excluído. Inative-o, se não usa mais.',
      ),
    )
    const status = vi.spyOn(inventoryService, 'setItemStatus').mockResolvedValue({ ...ITEM, is_active: false })
    await mountView('admin')

    await chooseMenu('Excluir insumo')
    bodyButton('Excluir').click()
    await flushPromises()

    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('Este insumo está em uso em fichas, compras')
    bodyButton('Inativar').click()
    await flushPromises()
    expect(status).toHaveBeenCalledWith(ITEM.id, false)
  })
})

describe('ItemDetailView after the count series (Inventory 32)', () => {
  it('writes the raw balance note on a raw item only', async () => {
    // case 37
    await mountView('admin')
    expect(wrapper!.get('[data-part="raw-balance-note"]').text()).toBe(
      'O saldo do comprado é o da última contagem mais as entradas depois dela. O consumo do dia a dia só aparece na próxima contagem.',
    )
    wrapper!.unmount()

    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, kind: 'semi_prepared', is_newly_created: false })
    vi.spyOn(inventoryService, 'getRecipeByItem').mockResolvedValue(null as never)
    vi.spyOn(inventoryService, 'listItemLots').mockResolvedValue([])
    await mountView('admin')
    expect(wrapper!.find('[data-part="raw-balance-note"]').exists()).toBe(false)
  })

  it('does not offer "Declarar perda" in "Ações" of a raw item (Inventory 41, decision 159)', async () => {
    // case 07 (Inventory 41 §16)
    await mountView('admin')

    expect(await openMenu()).not.toContain('Declarar perda')
  })
})

describe('ItemDetailView for the cook (Inventory 41 §10.2)', () => {
  const cookItem = {
    id: ITEM.id,
    name: 'Milho em conserva',
    unit: 'kg',
    kind: 'raw',
    category: { ...SECOS, is_active: true },
    group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
    is_active: true,
    is_resale: false,
    correction_factor: '1.00',
  } as const

  it('shows name, unit, category and kind only, with no balance, lots, history nor actions', async () => {
    // case 03 (Inventory 41 §16): decision 159 gives the cook the item without stock
    const cookGet = vi.spyOn(inventoryService, 'getCookItem').mockResolvedValue(cookItem)
    const stockGet = vi.spyOn(inventoryService, 'getItem').mockRejectedValue(new Error('not for the cook'))
    const history = vi.spyOn(inventoryService, 'getItemHistory')
    const categories = vi.spyOn(inventoryService, 'listCategoryOptions')
    await mountView('cook')
    await flushPromises()

    expect(cookGet).toHaveBeenCalledWith(ITEM.id)
    expect(stockGet).not.toHaveBeenCalled()
    expect(history).not.toHaveBeenCalled()
    expect(categories).not.toHaveBeenCalled()
    const text = wrapper!.text()
    expect(text).toContain('Milho em conserva')
    expect(text).toContain('kg')
    expect(text).not.toContain('Saldo')
    expect(text).not.toContain('Histórico')
    expect(text).not.toContain('Ações')
    expect(text).not.toContain('Ver lotes')
  })

  it('links a semi-prepared item to its lots, and shows no balance', async () => {
    // case 03, semi-prepared branch (decision 122: the portions are what the cook sees)
    vi.spyOn(inventoryService, 'getCookItem').mockResolvedValue({ ...cookItem, kind: 'semi_prepared' })
    await mountView('cook')
    await flushPromises()

    expect(wrapper!.find('a[href*="/producao/lotes"]').exists()).toBe(true)
    expect(wrapper!.text()).toContain('Ver lotes')
    expect(wrapper!.text()).not.toContain('Saldo')
  })
})

describe('ItemDetailView · suppliers (Inventory 56)', () => {
  it('59: shows the card after the packages and before the history, for the admin', async () => {
    vi.mocked(inventoryService.listItemSuppliers).mockResolvedValue([itemSupplier()])
    await mountView('admin')
    const text = wrapper!.text()
    expect(text).toContain('Hortifrúti São José')
    expect(text.indexOf('Fardos de compra')).toBeLessThan(text.indexOf('Fornecedores vinculados'))
    expect(text.indexOf('Fornecedores vinculados')).toBeLessThan(text.indexOf('Histórico'))
  })

  it('60: the cook has no card and the suppliers route is never asked', async () => {
    vi.spyOn(inventoryService, 'getCookItem').mockResolvedValue({
      id: ITEM.id,
      name: 'Milho em conserva',
      unit: 'kg',
      group: { id: GROUP.id, name: 'Geral', is_system: false },
      category: null,
      kind: 'raw',
    } as never)
    await mountView('cook')
    expect(wrapper!.text()).not.toContain('Fornecedores vinculados')
    expect(inventoryService.listItemSuppliers).not.toHaveBeenCalled()
  })

  it('61: a semi-prepared item shows only the note and does not ask the API', async () => {
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, kind: 'semi_prepared' } as Item)
    await mountView('admin')
    expect(wrapper!.get('[data-part="no-suppliers"]').text()).toBe('Insumos produzidos não têm fornecedor.')
    expect(wrapper!.text()).not.toContain('Fornecedores vinculados')
    expect(inventoryService.listItemSuppliers).not.toHaveBeenCalled()
  })

  it('62: the notice of the card appears in the floating alert of the page', async () => {
    vi.mocked(inventoryService.listItemSuppliers).mockResolvedValue([itemSupplier()])
    vi.spyOn(inventoryService, 'setSupplierPrice').mockResolvedValue()
    await mountView('admin')
    wrapper!.get('[aria-label="Editar preço de Hortifrúti São José"]').element.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    await flushPromises()
    await typeDecimal('price', '26,00')
    ;[...document.querySelectorAll<HTMLElement>('[role="dialog"] button')].find((b) => b.textContent?.trim() === 'Salvar')!.click()
    await flushPromises()
    expect(wrapper!.text()).toContain('Preço atualizado.')
  })

  it('63: a deleted item turns the page into "Insumo não encontrado"', async () => {
    vi.mocked(inventoryService.listItemSuppliers).mockResolvedValue([itemSupplier()])
    vi.spyOn(inventoryService, 'unlinkSupplier').mockRejectedValue(apiError(404, 'ITEM_NOT_FOUND', 'Insumo não encontrado.'))
    await mountView('admin')
    vi.mocked(inventoryService.getItem).mockRejectedValue(apiError(404, 'ITEM_NOT_FOUND', 'Insumo não encontrado.'))
    wrapper!.get('[aria-label="Desvincular Hortifrúti São José"]').element.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="alertdialog"] button, [role="dialog"] button')].find((b) => b.textContent?.trim() === 'Desvincular')!.click()
    await flushPromises()
    expect(wrapper!.text()).toContain('Insumo não encontrado')
  })
})
