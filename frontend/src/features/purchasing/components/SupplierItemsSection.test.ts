import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { usePendingItemChanges } from '../composables/usePendingItemChanges'
import { supplierService } from '../service'
import type { ItemOption, SupplierItem, SupplierItemRef } from '../types'
import ItemSearchField from './ItemSearchField.vue'
import SupplierItemsSection from './SupplierItemsSection.vue'

const SUPPLIER_ID = '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f'

function ref(index: number, name = `Insumo ${index}`): SupplierItemRef {
  return {
    id: `3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e${String(index).padStart(2, '0')}`,
    name,
    sku: `SK-${index}`,
    category_name: 'Secos',
    unit: 'kg',
    base_unit: 'g',
    is_active: true,
  }
}

function row(index: number, overrides: Partial<SupplierItem> = {}): SupplierItem {
  return {
    item: ref(index),
    price: '10.0000',
    price_updated_at: '2026-12-12T15:00:00.000Z',
    price_source: 'manual',
    linked_at: '2026-09-03T10:00:00.000Z',
    ...overrides,
  }
}

function page(rows: SupplierItem[], meta: { page?: number; total_items?: number; total_pages?: number } = {}) {
  return { data: rows, meta: { page: 1, page_size: 10, total_items: rows.length, total_pages: 1, ...meta } }
}

let wrapper: VueWrapper | undefined
let pending: ReturnType<typeof usePendingItemChanges>

function mountSection(props: { itemCount?: number; errors?: Record<string, string>; supplierActive?: boolean } = {}) {
  pending = usePendingItemChanges()
  wrapper = mount(
    defineComponent({
      props: { errors: { type: Object, default: () => ({}) } },
      setup: (hostProps) => () =>
        h(BaseTooltipProvider, () =>
          h(SupplierItemsSection, {
            supplierId: SUPPLIER_ID,
            itemCount: props.itemCount ?? 12,
            supplierActive: props.supplierActive ?? true,
            pending,
            errors: hostProps.errors as Record<string, string>,
          }),
        ),
    }),
    {
      attachTo: document.body,
      props: { errors: props.errors ?? {} },
      global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  return wrapper
}

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  vi.spyOn(supplierService, 'listItemOptions').mockResolvedValue([])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

const dialogButton = (text: string) =>
  Array.from(document.body.querySelectorAll('button')).find((b) => b.textContent?.trim() === text) as HTMLButtonElement | undefined
const bodyText = () => wrapper!.text()

async function chooseFromSearch(item: SupplierItemRef): Promise<void> {
  const option: ItemOption = { item, is_linked: false, at_supplier_limit: false }
  wrapper!.findComponent(ItemSearchField).vm.$emit('select', option)
  await flushPromises()
}

describe('SupplierItemsSection (Purchasing 04 §9.1)', () => {
  it('shows the badge with the count and follows the pending links and unlinks', async () => {
    // case 39
    vi.spyOn(supplierService, 'listSupplierItems').mockResolvedValue(page([row(1), row(2)], { total_items: 12, total_pages: 2 }))
    mountSection()
    await flushPromises()
    expect(bodyText()).toContain('12 insumos')

    pending.linkItem(ref(50, 'Manteiga'), null)
    await flushPromises()
    expect(bodyText()).toContain('13 insumos')

    pending.removeLink(ref(50).id)
    pending.unlink(row(1).item.id, 1)
    await flushPromises()
    expect(bodyText()).toContain('11 insumos')
  })

  it('opens the dialog from the search, puts the confirmed item on page 1 with "Novo" and announces it', async () => {
    // case 40
    const list = vi.spyOn(supplierService, 'listSupplierItems').mockResolvedValue(page([row(1)]))
    mountSection()
    await flushPromises()

    await chooseFromSearch(ref(50, 'Manteiga'))
    expect(document.body.textContent).toContain('Editar preço')
    dialogButton('Vincular')!.click()
    await flushPromises()

    expect(pending.changes.value.link.map((link) => link.item.name)).toEqual(['Manteiga'])
    expect(bodyText()).toContain('Manteiga')
    expect(bodyText()).toContain('Novo')
    expect(wrapper!.get('[role="status"]').text()).toBe('Manteiga será vinculado ao salvar.')
    expect(list).toHaveBeenLastCalledWith(SUPPLIER_ID, 1)
  })

  it('cancelling the dialog does not link', async () => {
    // case 40
    vi.spyOn(supplierService, 'listSupplierItems').mockResolvedValue(page([row(1)]))
    mountSection()
    await flushPromises()

    await chooseFromSearch(ref(50, 'Manteiga'))
    dialogButton('Cancelar')!.click()
    await flushPromises()

    expect(pending.changes.value.link).toEqual([])
  })

  it('marks a corrected price "Alterado" and removes the mark when it goes back to the saved one', async () => {
    // case 41
    vi.spyOn(supplierService, 'listSupplierItems').mockResolvedValue(page([row(1)]))
    mountSection()
    await flushPromises()

    await wrapper!.get('button[aria-label="Editar preço de Insumo 1"]').trigger('click')
    await flushPromises()
    const input = document.body.querySelector<HTMLInputElement>('input[name="price"]')!
    input.focus()
    input.value = '12,5'
    input.dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
    dialogButton('Aplicar')!.click()
    await flushPromises()

    expect(bodyText()).toContain('Alterado')
    expect(pending.operations.value).toBe(1)

    pending.setPrice({ itemId: row(1).item.id, serverPrice: '10.0000' }, '10.0000', 1)
    await flushPromises()
    expect(bodyText()).not.toContain('Alterado')
    expect(pending.operations.value).toBe(0)
  })

  it('keeps the pending changes when the page changes and comes back', async () => {
    // case 42
    const list = vi.spyOn(supplierService, 'listSupplierItems')
    list.mockImplementation(async (_id, pageNumber) =>
      pageNumber === 1
        ? page([row(1)], { total_items: 12, total_pages: 2 })
        : page([row(2)], { page: 2, total_items: 12, total_pages: 2 }),
    )
    mountSection()
    await flushPromises()
    pending.unlink(row(1).item.id, 1)
    await flushPromises()
    expect(bodyText()).toContain('Será desvinculado ao salvar')

    const pageButton = (label: RegExp) => wrapper!.findAll('button').find((b) => label.test(b.attributes('aria-label') ?? b.text()))
    await pageButton(/próxima/i)!.trigger('click')
    await flushPromises()
    expect(bodyText()).toContain('Insumo 2')
    await pageButton(/anterior/i)!.trigger('click')
    await flushPromises()

    expect(pending.changes.value.unlink).toHaveLength(1)
    expect(bodyText()).toContain('Será desvinculado ao salvar')
  })

  it('shows the empty message and, on a load error, "Tentar novamente"', async () => {
    // case 43
    vi.spyOn(supplierService, 'listSupplierItems').mockResolvedValueOnce(page([]))
    mountSection({ itemCount: 0 })
    await flushPromises()
    expect(bodyText()).toContain('Nenhum insumo vinculado.')
    wrapper!.unmount()

    const failing = vi.spyOn(supplierService, 'listSupplierItems').mockRejectedValue(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão com o servidor.'))
    mountSection()
    await flushPromises()
    expect(bodyText()).toContain('Sem conexão com o servidor.')
    failing.mockResolvedValue(page([row(1)]))
    await wrapper!.findAll('button').find((b) => b.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(bodyText()).toContain('Insumo 1')
  })

  it('takes the user to the page of a row with a save error', async () => {
    // case 44
    const list = vi.spyOn(supplierService, 'listSupplierItems').mockImplementation(async (_id, pageNumber) =>
      pageNumber === 2 ? page([row(2)], { page: 2, total_items: 12, total_pages: 2 }) : page([row(1)], { total_items: 12, total_pages: 2 }),
    )
    mountSection()
    await flushPromises()
    pending.setPrice({ itemId: row(2).item.id, serverPrice: '10.0000' }, '11.0000', 2)

    await wrapper!.setProps({ errors: { [row(2).item.id]: 'Este insumo não está vinculado ao fornecedor.' } })
    await flushPromises()

    expect(list).toHaveBeenLastCalledWith(SUPPLIER_ID, 2)
    expect(wrapper!.get('tbody [role="alert"]').text()).toBe('Este insumo não está vinculado ao fornecedor.')
  })
})
