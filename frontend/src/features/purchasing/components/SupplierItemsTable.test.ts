import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { PendingLink, SupplierItem, SupplierItemRef } from '../types'
import SupplierItemsTable from './SupplierItemsTable.vue'

const REF: SupplierItemRef = {
  id: '3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Leite integral',
  sku: 'LT-014',
  category_name: 'Laticínios',
  unit: 'l',
  base_unit: 'ml',
  is_active: true,
}
const ROW: SupplierItem = {
  item: REF,
  price: '24.5000',
  price_updated_at: '2026-12-12T15:00:00.000Z',
  price_source: 'entry',
  linked_at: '2026-09-03T10:00:00.000Z',
}

let wrapper: VueWrapper | undefined

function mountTable(props: Record<string, unknown> = {}) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(SupplierItemsTable, { rows: [ROW], ...props })) },
    { attachTo: document.body },
  )
  return wrapper
}

const table = () => wrapper!.findComponent(SupplierItemsTable)
const emitted = (name: string) => (table().emitted(name) ?? []) as unknown[][]
const button = (text: string) => wrapper!.findAll('button').find((b) => b.text() === text)

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('SupplierItemsTable (Purchasing 04 §9.2)', () => {
  it('shows the name, the SKU and category, the price, the date and the origin', () => {
    // case 18
    mountTable()

    const text = wrapper!.get('tbody tr').text()
    expect(text).toContain('Leite integral')
    expect(text).toContain('SKU LT-014 · Laticínios')
    expect(text).toContain('R$ 24,50 / L')
    expect(text).toContain('12/12/2026')
    expect(text).toContain('Entrada')
  })

  it('shows "Sem preço" and "Informar preço", which asks to edit the price', async () => {
    // case 19
    mountTable({ rows: [{ ...ROW, price: null, price_updated_at: null, price_source: null }] })

    expect(wrapper!.get('tbody tr').text()).toContain('Sem preço')
    await button('Informar preço')!.trigger('click')

    expect(emitted('editPrice')).toHaveLength(1)
    expect(emitted('editPrice')[0]![0]).toMatchObject({ kind: 'saved' })
  })

  it('shows the "Inativo" badge of an inactive item', () => {
    // case 20
    mountTable({ rows: [{ ...ROW, item: { ...REF, is_active: false } }] })

    expect(wrapper!.get('tbody tr').text()).toContain('Inativo')
  })

  it('shows a new line before the saved ones with "Novo" and "Ao salvar", and its trash asks to remove the link', async () => {
    // case 21
    const link: PendingLink = { item: { ...REF, id: 'new-1', name: 'Manteiga' }, price: '38.9000' }
    mountTable({ newLinks: [link] })

    const [first, second] = wrapper!.findAll('tbody tr')
    expect(first!.text()).toContain('Manteiga')
    expect(first!.text()).toContain('Novo')
    expect(first!.text()).toContain('Ao salvar')
    expect(second!.text()).toContain('Leite integral')
    await first!.get('button[aria-label="Desvincular Manteiga"]').trigger('click')
    expect(emitted('removeLink')[0]![0]).toEqual(link)
  })

  it('shows the pending price with "Alterado"', () => {
    // case 22
    mountTable({ priceChanges: { [REF.id]: '30.0000' } })

    const text = wrapper!.get('tbody tr').text()
    expect(text).toContain('R$ 30,00 / L')
    expect(text).toContain('Alterado')
    expect(text).toContain('Ao salvar')
  })

  it('dims a pending unlink, says so and offers "Desfazer"', async () => {
    // case 23
    mountTable({ unlinks: [REF.id] })

    const row = wrapper!.get('tbody tr')
    expect(row.text()).toContain('Será desvinculado ao salvar. O histórico de preço continua.')
    await button('Desfazer')!.trigger('click')
    expect(emitted('undoUnlink')).toHaveLength(1)
  })

  it('shows the error of the line under the name with role alert', () => {
    // case 24
    mountTable({ errors: { [REF.id]: 'Este insumo já está vinculado ao fornecedor.' } })

    expect(wrapper!.get('tbody [role="alert"]').text()).toBe('Este insumo já está vinculado ao fornecedor.')
  })

  it('turns off what would create an operation at the limit, but not for a line that already has one', () => {
    // case 25
    const other: SupplierItem = { ...ROW, item: { ...REF, id: 'other', name: 'Queijo' }, price: null, price_updated_at: null, price_source: null }
    mountTable({ rows: [ROW, other], limited: true, priceChanges: { [REF.id]: '30.0000' } })

    const [withOperation, without] = wrapper!.findAll('tbody tr')
    expect(without!.get('button[aria-label="Desvincular Queijo"]').attributes('aria-disabled')).toBe('true')
    expect(without!.findAll('button').find((b) => b.text() === 'Informar preço')!.attributes('disabled')).toBeDefined()
    expect(withOperation!.get('button[aria-label="Desvincular Leite integral"]').attributes('aria-disabled')).toBeUndefined()
  })

  it('renders cards with the same data on a phone', () => {
    // case 26
    mountTable({ phone: true })

    const text = wrapper!.get('[data-part="stacked"]').text()
    expect(text).toContain('Leite integral')
    expect(text).toContain('R$ 24,50 / L')
    expect(wrapper!.find('table').exists()).toBe(false)
  })
})
