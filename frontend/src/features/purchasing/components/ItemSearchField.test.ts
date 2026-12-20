import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import { supplierService } from '../service'
import type { ItemOption, SupplierItemRef } from '../types'
import ItemSearchField from './ItemSearchField.vue'

const SUPPLIER_ID = '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f'

function option(index: number, flags: Partial<ItemOption> = {}): ItemOption {
  const item: SupplierItemRef = {
    id: `3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5${index}`,
    name: `Leite ${index}`,
    sku: `LT-0${index}`,
    category_name: 'Laticínios',
    unit: 'l',
    base_unit: 'ml',
    is_active: true,
  }
  return { item, is_linked: false, at_supplier_limit: false, ...flags }
}

let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountField(props: Record<string, unknown> = {}) {
  wrapper = mount(ItemSearchField, {
    props: { supplierId: SUPPLIER_ID, supplierActive: true, ...props },
    attachTo: document.body,
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

async function type(term: string): Promise<void> {
  vi.useFakeTimers()
  await wrapper!.get('input').setValue(term)
  await vi.advanceTimersByTimeAsync(350)
  vi.useRealTimers()
  await flushPromises()
}

const options = () => [...document.querySelectorAll<HTMLElement>('[role="option"]')]
const optionOf = (name: string) => options().find((node) => node.textContent?.includes(name))!

describe('ItemSearchField (Purchasing 04 §9.3)', () => {
  it('does not search with one letter and shows the hint', async () => {
    // case 27
    const search = vi.spyOn(supplierService, 'listItemOptions').mockResolvedValue([])
    await mountField()

    await type('l')

    expect(search).not.toHaveBeenCalled()
    expect(document.body.textContent).toContain('Digite ao menos 2 letras.')
  })

  it('disables the options already linked or waiting to be linked, with "Já vinculado"', async () => {
    // case 28
    vi.spyOn(supplierService, 'listItemOptions').mockResolvedValue([option(1, { is_linked: true }), option(2), option(3)])
    await mountField({ pendingLinkIds: [option(3).item.id] })
    await type('leite')

    expect(optionOf('Leite 1').getAttribute('aria-disabled')).toBe('true')
    expect(optionOf('Leite 1').textContent).toContain('Já vinculado')
    expect(optionOf('Leite 3').textContent).toContain('Já vinculado')
    expect(optionOf('Leite 2').getAttribute('aria-disabled')).toBeNull()
  })

  it('disables an item that reached the limit, with the limit text', async () => {
    // case 29
    vi.spyOn(supplierService, 'listItemOptions').mockResolvedValue([option(1, { at_supplier_limit: true })])
    await mountField()
    await type('leite')

    expect(optionOf('Leite 1').getAttribute('aria-disabled')).toBe('true')
    expect(optionOf('Leite 1').textContent).toContain('Limite de 20 fornecedores')
  })

  it('emits select with the option and clears the field when one is chosen', async () => {
    // case 30
    vi.spyOn(supplierService, 'listItemOptions').mockResolvedValue([option(1), option(2)])
    await mountField()
    await type('leite')

    optionOf('Leite 2').click()
    await flushPromises()

    expect(wrapper!.emitted('select')![0]![0]).toMatchObject({ item: { name: 'Leite 2' } })
    expect((wrapper!.get('input').element as HTMLInputElement).value).toBe('')
  })

  it('disables the field with the right hint: inactive supplier or 100 operations', async () => {
    // case 31
    await mountField({ supplierActive: false })
    expect(wrapper!.get('input').attributes('disabled')).toBeDefined()
    expect(wrapper!.text()).toContain('Reative o fornecedor para vincular novos insumos.')
    wrapper!.unmount()

    await mountField({ atOperationLimit: true })
    expect(wrapper!.get('input').attributes('disabled')).toBeDefined()
    expect(wrapper!.text()).toContain('Limite de 100 alterações de insumos por salvamento. Salve para continuar.')
  })

  it('asks to refine the search when 20 results come', async () => {
    // case 32
    vi.spyOn(supplierService, 'listItemOptions').mockResolvedValue(Array.from({ length: 20 }, (_, index) => option(index % 10, { item: { ...option(index % 10).item, id: `3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e${String(index).padStart(2, '0')}` } })))
    await mountField()
    await type('leite')

    expect(wrapper!.text()).toContain('Refine a busca para ver outros insumos.')
  })
})
