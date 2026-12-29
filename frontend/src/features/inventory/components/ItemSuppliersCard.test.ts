import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { SUPPLIER_SEARCH_DEBOUNCE_MS } from '../constants'
import { inventoryService } from '../service'
import type { Item, ItemSupplier } from '../types'
import ItemSuppliersCard from './ItemSuppliersCard.vue'
import { INACTIVE_SUPPLIER, SUPPLIER_A, itemSupplier, supplierItem } from './item-suppliers.fixtures'

let wrapper: VueWrapper | undefined
let notices: [string, string][] = []

async function mountCard(item: Item = supplierItem()) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () => h(ItemSuppliersCard, { item, onNotice: (message: string, tone: string) => notices.push([message, tone]) })),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }], router] } },
  )
  await flushPromises()
}

const lines = () => wrapper!.findAll('[data-part="supplier-line"]')
const addButton = () => [...wrapper!.element.querySelectorAll('button')].find((b) => b.textContent?.includes('Vincular fornecedor')) as HTMLButtonElement
const byLabel = (label: string) => (wrapper!.element as HTMLElement).querySelector<HTMLButtonElement>(`[aria-label="${label}"]`)!
// BaseIconButton uses aria-disabled, not the native attribute (it keeps the tooltip)
const off = (button: HTMLElement) => button.getAttribute('aria-disabled') === 'true'

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  notices = []
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('ItemSuppliersCard', () => {
  it('31: shows skeletons while loading, with the link button off', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockImplementation(() => new Promise(() => {}))
    await mountCard()
    expect(wrapper!.find('[data-part="suppliers-loading"]').exists()).toBe(true)
    expect(addButton().disabled).toBe(true)
  })

  it('32: lists suppliers with vendor, price, date, origin and the counter', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([itemSupplier(), INACTIVE_SUPPLIER])
    await mountCard()
    expect(lines()).toHaveLength(2)
    const first = lines()[0]!.text()
    expect(first).toContain('Hortifrúti São José')
    expect(first).toContain('Vendedor: Rafael Souza')
    expect(first).toContain('R$ 24,50 / kg')
    expect(first).toContain('12/12/2026 · Entrada')
    const second = lines()[1]!.text()
    expect(second).toContain('Inativo')
    expect(second).toContain('Sem preço')
    expect(second).toContain('Informar preço')
    expect(wrapper!.text()).toContain('2 de 20 fornecedores')
  })

  it('33: shows the empty state', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([])
    await mountCard()
    const empty = wrapper!.get('[data-part="suppliers-empty"]').text()
    expect(empty).toContain('Nenhum fornecedor vinculado.')
    expect(empty).toContain('Vincule um fornecedor para guardar o preço dele')
  })

  it('34: shows the error and reads again on "Tentar novamente"', async () => {
    const list = vi.spyOn(inventoryService, 'listItemSuppliers').mockRejectedValueOnce(new Error('x'))
    await mountCard()
    expect(wrapper!.find('[role="alert"]').exists()).toBe(true)
    list.mockResolvedValue([itemSupplier()])
    const retry = [...wrapper!.element.querySelectorAll('button')].find((b) => b.textContent?.includes('Tentar novamente'))!
    retry.click()
    await flushPromises()
    expect(lines()).toHaveLength(1)
  })

  it('35: an inactive item cannot get new links, but its rows still act', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([itemSupplier()])
    await mountCard(supplierItem({ is_active: false }))
    expect(addButton().disabled).toBe(true)
    expect(wrapper!.get('[data-part="suppliers-hint"]').text()).toBe('Reative o insumo para vincular fornecedores.')
    expect(off(byLabel('Editar preço de Hortifrúti São José'))).toBe(false)
    expect(off(byLabel('Desvincular Hortifrúti São José'))).toBe(false)
  })

  it('36: 20 suppliers turn the link button off with the hint', async () => {
    const twenty = Array.from({ length: 20 }, (_, index) =>
      itemSupplier({ supplier: { id: `6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a${String(index).padStart(2, '0')}`, name: `Fornecedor ${index}`, is_active: true } }),
    )
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue(twenty)
    await mountCard()
    expect(addButton().disabled).toBe(true)
    expect(wrapper!.get('[data-part="suppliers-hint"]').text()).toBe('Limite de 20 fornecedores por insumo atingido.')
  })

  it('37: "Vincular fornecedor" opens the dialog', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([])
    await mountCard()
    addButton().click()
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('Vincular fornecedor')
  })

  it('38: the pencil and "Informar preço" open "Editar preço"', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([INACTIVE_SUPPLIER])
    await mountCard()
    const inform = [...lines()[0]!.element.querySelectorAll('button')].find((b) => b.textContent?.includes('Informar preço'))!
    inform.click()
    await flushPromises()
    const text = document.querySelector('[role="dialog"]')?.textContent ?? ''
    expect(text).toContain('Editar preço')
    expect(text).toContain('Laticínios Boa Vista · Milho em conserva')
  })

  it('39: the bin asks for the confirmation with the approved text', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([itemSupplier()])
    await mountCard()
    byLabel('Desvincular Hortifrúti São José').click()
    await flushPromises()
    const text = document.querySelector('[role="alertdialog"], [role="dialog"]')?.textContent ?? ''
    expect(text).toContain('Desvincular Hortifrúti São José?')
    expect(text).toContain('O histórico de preços fica guardado.')
  })

  it('40: confirming unlinks, reads the list and tells the page', async () => {
    const list = vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValueOnce([itemSupplier()]).mockResolvedValue([])
    const unlink = vi.spyOn(inventoryService, 'unlinkSupplier').mockResolvedValue()
    await mountCard()
    byLabel('Desvincular Hortifrúti São José').click()
    await flushPromises()
    const confirm = [...document.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Desvincular')!
    confirm.click()
    await flushPromises()
    expect(unlink).toHaveBeenCalledWith(SUPPLIER_A, supplierItem().id)
    expect(list).toHaveBeenCalledTimes(2)
    expect(lines()).toHaveLength(0)
    expect(notices).toEqual([['Fornecedor desvinculado.', 'success']])
  })

  it('41: an inactive supplier keeps the actions and the muted background', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([INACTIVE_SUPPLIER])
    await mountCard()
    expect(lines()[0]!.classes()).toContain('bg-surface-muted')
    expect(off(byLabel('Editar preço de Laticínios Boa Vista'))).toBe(false)
    expect(off(byLabel('Desvincular Laticínios Boa Vista'))).toBe(false)
  })

  it('42 and 43: while an action runs everything is off; the labels name the supplier', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([itemSupplier()])
    vi.spyOn(inventoryService, 'unlinkSupplier').mockImplementation(() => new Promise(() => {}))
    await mountCard()
    byLabel('Desvincular Hortifrúti São José').click()
    await flushPromises()
    const confirm = [...document.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Desvincular')!
    confirm.click()
    await flushPromises()
    expect(off(byLabel('Editar preço de Hortifrúti São José'))).toBe(true)
    expect(off(byLabel('Desvincular Hortifrúti São José'))).toBe(true)
    expect(addButton().disabled).toBe(true)
  })

  it('44: an unknown origin shows "Alterado" and keeps the whole list', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([itemSupplier({ price_source: 'import' }), INACTIVE_SUPPLIER])
    await mountCard()
    expect(lines()).toHaveLength(2)
    expect(lines()[0]!.text()).toContain('12/12/2026 · Alterado')
  })

  it('45: the price uses the unit of the row', async () => {
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([itemSupplier({ price: '0.0100', unit: 'g' })])
    await mountCard()
    expect(lines()[0]!.text()).toContain('R$ 0,01 / g')
  })

  it('46: after linking, the notice goes to the page and the focus goes back to "Vincular fornecedor"', async () => {
    const list = vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValueOnce([]).mockResolvedValue([itemSupplier()])
    vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue([
      { id: SUPPLIER_A, name: 'Hortifrúti São José', is_active: true, primary_vendor: null },
    ])
    const link = vi.spyOn(inventoryService, 'linkSupplier').mockResolvedValue()
    await mountCard()
    addButton().click()
    await flushPromises()
    const combo = document.querySelector<HTMLInputElement>('[role="dialog"] input[role="combobox"]')!
    combo.focus()
    combo.value = 'hort'
    combo.dispatchEvent(new Event('input'))
    await new Promise((resolve) => setTimeout(resolve, SUPPLIER_SEARCH_DEBOUNCE_MS + 50))
    await flushPromises()
    const option = document.querySelector('[role="option"]')!
    option.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerType: 'mouse' }))
    ;(option as HTMLElement).click()
    await flushPromises()
    document.querySelector<HTMLFormElement>('[role="dialog"] form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 120))
    await flushPromises()
    expect(link).toHaveBeenCalledWith(SUPPLIER_A, supplierItem().id, null)
    expect(list).toHaveBeenCalledTimes(2)
    expect(lines()).toHaveLength(1)
    expect(notices).toEqual([['Fornecedor vinculado.', 'success']])
    expect(document.activeElement).toBe(addButton())
  })
})

describe('ItemSuppliersCard · rows', () => {
  it('sorts nothing: shows the order of the API', async () => {
    const rows: ItemSupplier[] = [INACTIVE_SUPPLIER, itemSupplier()]
    vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue(rows)
    await mountCard()
    expect(lines()[0]!.text()).toContain('Laticínios Boa Vista')
  })
})
