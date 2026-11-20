import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseInput, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { pairingProduct, pairingProducts } from '../fixtures'
import type { PairingProduct } from '../types'
import PairingTable from './PairingTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountTable(products: PairingProduct[]) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PairingTable, { products })) },
    { attachTo: document.body, global: { stubs: { TargetPicker: { props: ['product'], template: '<div data-part="picker" />' } } } },
  )
  return wrapper
}

/** Twelve pending products with value and one without, as many as the frame's tab. */
const twelve = () =>
  Array.from({ length: 12 }, (_, index) =>
    pairingProduct({ code: `C${index}`, key: `C${index}`, name: `PRODUTO ${index}`, no_value: index === 0, revenue: index === 0 ? null : '10.00' }),
  )

describe('PairingTable', () => {
  it('counts each tab and filters by the search', async () => {
    // Sales 12 · case 08
    const view = mountTable(pairingProducts())
    const tabs = view.getComponent(BaseSegmentedControl)

    expect(tabs.props('options').map((option: { label: string }) => option.label)).toEqual(['Pendentes (5)', 'Pareados (1)', 'Ignorados (1)'])
    expect(view.findAll('tbody tr:not([data-part="group"])')).toHaveLength(5)

    view.getComponent(BaseInput).vm.$emit('update:modelValue', 'chopp')
    await flushPromises()
    expect(view.findAll('tbody tr:not([data-part="group"])').map((row) => row.get('[data-part="product-name"]').text())).toEqual([
      'CHOPP BRAHMA HAPPY HOUR',
    ])

    view.getComponent(BaseInput).vm.$emit('update:modelValue', '')
    tabs.vm.$emit('update:modelValue', 'paired')
    await flushPromises()
    expect(view.get('tbody').text()).toContain('PIZZA MARGHERITA G')
    expect(view.get('tbody').text()).toContain('REC-020 · Pizza Margherita G')
  })

  it('opens the groups and pages ten rows at a time', async () => {
    // Sales 12 · case 09
    const view = mountTable(twelve())
    const groups = view.findAll('tbody tr[data-part="group"]').map((row) => row.text())

    expect(groups[0]).toContain('Sem valor de venda')
    expect(groups[0]).toContain('Pode ser brinde ou item de combo. Confira antes de ligar.')
    expect(groups[1]).toContain('Mais vendidos')
    expect(groups[1]).toContain('Ordenados pela receita, para a cobertura subir mais rápido.')
    expect(view.findAll('tbody tr:not([data-part="group"])')).toHaveLength(10)
    expect(view.text()).toContain('Página 1 de 2')
  })

  it('offers "Aceitar todas" with the high-confidence suggestions, and hides it without any', async () => {
    // Sales 12 · case 10: the review one and the linked one do not count
    const view = mountTable(pairingProducts())
    const all = view.findAll('button').find((button) => button.text().startsWith('Aceitar todas as sugestões'))!

    expect(all.text()).toBe('Aceitar todas as sugestões (3)')
    await all.trigger('click')
    expect(view.findComponent(PairingTable).emitted('acceptAll')).toHaveLength(1)
    view.unmount()

    const none = mountTable([pairingProduct()])
    expect(none.findAll('button').some((button) => button.text().startsWith('Aceitar todas'))).toBe(false)
  })

  it('shows the suggestion with its badge and accepts it', async () => {
    const view = mountTable(pairingProducts())
    const first = view.findAll('tbody tr:not([data-part="group"])')[0]!

    expect(first.get('[data-part="suggestion"]').text()).toContain('Alta')
    expect(first.get('[data-part="suggestion"]').text()).toContain('Ficha: Nhoque ao Molho Bolonhesa (REC-063)')
    expect(first.get('[data-part="sold"]').text()).toContain('4 un')
    expect(first.get('[data-part="sold"]').text()).toContain('sem valor')
    await first.findAll('button').find((button) => button.text() === 'Aceitar')!.trigger('click')
    expect(view.findComponent(PairingTable).emitted('accept')![0]![0]).toMatchObject({ key: '1548' })
    const chopp = view.findAll('tbody tr').find((row) => row.text().includes('CHOPP'))!
    expect(chopp.get('[data-part="suggestion"]').text()).toBe('Sem sugestão de ficha')
  })

  it('goes back to the last page that still has rows', async () => {
    // Review of Sales 12: linking the last row of the last page must not leave an empty page
    const products = twelve()
    const view = mountTable(products)
    await view.findAll('nav button').find((button) => button.text() === '2')!.trigger('click')
    expect(view.findAll('tbody tr:not([data-part="group"])')).toHaveLength(2)

    view.unmount()
    const linked = products.map((product, index) => (index >= 10 ? { ...product, status: 'linked' as const } : product))
    const table = mount(PairingTable, {
      props: { products },
      global: { stubs: { TargetPicker: true, SuggestionCell: true, BaseTooltip: true } },
    })
    await table.findAll('nav button').find((button) => button.text() === '2')!.trigger('click')
    await table.setProps({ products: linked })
    expect(table.findAll('tbody tr:not([data-part="group"])')).toHaveLength(10)
    table.unmount()
  })
})

