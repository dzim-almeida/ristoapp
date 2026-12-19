import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { LIST_QUANTITY_HINT } from '../constants'
import { purchaseListItem, SUPPLIER_REF } from '../purchase.fixtures'
import PurchaseListItemsTable from './PurchaseListItemsTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountTable(props: Record<string, unknown>) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PurchaseListItemsTable, { items: [purchaseListItem()], ...props })) },
    { attachTo: document.body },
  )
  return wrapper
}

const emitted = (name: string) => (wrapper!.findComponent(PurchaseListItemsTable).emitted(name) ?? []) as unknown[][]
const row = () => wrapper!.get('tbody tr').text()

describe('PurchaseListItemsTable (Purchasing 15 §9.5)', () => {
  it('shows the full row: name, SKU and category, supplier, last purchase and reference price', () => {
    // case 17
    mountTable({})

    const text = row()
    expect(text).toContain('Farinha de trigo')
    expect(text).toContain('SKU SEC-01 · Secos')
    expect(text).toContain('Alvorada')
    expect(text).toContain('da última compra')
    expect(text).toContain('10 kg · 12/12')
    expect(text).toContain('R$ 32,90/kg')
  })

  it('writes "Sem compras ainda", the lowest-price supplier and the "Sem preço" badge', () => {
    // case 18
    mountTable({
      items: [purchaseListItem({ last_purchase: null, supplier_source: 'lowest_price', reference_price: null, reference_source: null })],
    })

    const text = row()
    expect(text).toContain('Sem compras ainda')
    expect(text).toContain('menor preço vinculado')
    expect(text).toContain('Sem preço')
  })

  it('warns about an inactive supplier and about an unlinked one', () => {
    // case 19
    mountTable({
      items: [
        purchaseListItem({
          supplier: { ...purchaseListItem().supplier!, id: SUPPLIER_REF.id, name: 'Verde Vivo', is_active: false },
          supplier_source: null,
          problem: 'supplier_unavailable',
        }),
      ],
    })
    expect(row()).toContain('Fornecedor inativo: entra sem fornecedor')
    expect(row()).toContain('Sem fornecedor')
    expect(row()).toContain('Verde Vivo está inativo')
    wrapper!.unmount()

    mountTable({
      items: [
        purchaseListItem({
          supplier: { ...purchaseListItem().supplier!, name: 'Verde Vivo', is_active: true },
          supplier_source: null,
          problem: 'supplier_unavailable',
        }),
      ],
    })
    expect(row()).toContain('Verde Vivo não está mais vinculado')
  })

  it('warns about an inactive item and shows "—" as the reference', () => {
    // case 20
    mountTable({ items: [purchaseListItem({ problem: 'item_inactive', reference_price: null })] })

    expect(row()).toContain('Insumo inativo: não entra na compra')
    expect(wrapper!.get('tbody tr td:nth-child(4)').text()).toBe('—')
  })

  it('shows the count in the header badge and in the footer, with the quantity hint', () => {
    // case 21
    const items = Array.from({ length: 9 }, (_, index) => purchaseListItem({ id: `bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbb${index}0` }))
    mountTable({ items })

    expect(wrapper!.text().match(/9 insumos/g)).toHaveLength(2)
    expect(wrapper!.text()).toContain(LIST_QUANTITY_HINT)
  })

  it('turns the trash button on with `removable` and emits the id of the item; without it, no button', async () => {
    // case 22
    mountTable({})
    expect(wrapper!.find('tbody button').exists()).toBe(false)
    wrapper!.unmount()

    mountTable({ removable: true })
    await wrapper!.get('tbody button[aria-label="Remover Farinha de trigo da lista"]').trigger('click')
    expect(emitted('remove')).toEqual([['11111111-1111-4111-8111-111111111111']])
  })

  it('marks the items not saved yet with "Novo" and "—" as the last purchase (Purchasing 16 D4)', () => {
    mountTable({ pendingItemIds: ['11111111-1111-4111-8111-111111111111'], items: [purchaseListItem({ last_purchase: null })] })

    expect(row()).toContain('Novo')
    expect(row()).not.toContain('Sem compras ainda')
    expect(wrapper!.get('tbody tr td:nth-child(3)').text()).toBe('—')
  })

  it('shows the price of the last purchase of an item not saved yet, when the search knew it', () => {
    mountTable({ pendingItemIds: ['11111111-1111-4111-8111-111111111111'], items: [{ ...purchaseListItem({ last_purchase: null }), pending_last_price: '3.2000' }] })

    const cell = wrapper!.get('tbody tr td:nth-child(3)').text()
    expect(cell).toContain('R$ 3,20/kg')
    expect(cell).toContain('preço da última compra')
    expect(cell).not.toBe('—')
  })

  it('shows the error of an item on its row and the empty state when there are no items', () => {
    mountTable({ errors: { '11111111-1111-4111-8111-111111111111': 'Insumo inativo.' } })
    expect(row()).toContain('Insumo inativo.')
    wrapper!.unmount()

    mountTable({ items: [] })
    expect(wrapper!.text()).toContain('Nenhum insumo na lista')
    expect(wrapper!.text()).toContain('Busque os insumos que você compra sempre para incluir na lista.')
  })
})
