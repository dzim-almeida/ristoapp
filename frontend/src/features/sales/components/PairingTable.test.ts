import { type DOMWrapper, flushPromises, mount, type VueWrapper } from '@vue/test-utils'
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
    expect(groups[1]).toContain('Sem sugestão · mais vendidos')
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
    // Sales 17: the suggestion sits under the field; a row without one shows nothing there
    expect(chopp.find('[data-part="suggestion"]').exists()).toBe(false)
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

  it('opens the pending tab on the suggested rows, each group with its count', () => {
    // Sales 17 · case 05
    const view = mountTable(pairingProducts())
    const groups = view.findAll('tbody tr[data-part="group"]')

    expect(groups.map((row) => row.get('[data-part="group-title"]').text())).toEqual(['Com sugestão', 'Sem sugestão · mais vendidos'])
    expect(groups.map((row) => row.get('[data-part="group-count"]').text())).toEqual(['4', '1'])
    expect(names(view)).toEqual([
      'NHOQUE AO MOLHO BOLONHESA RODIZIO',
      'CALABRESA G',
      'FETTUCCINE AO BECHAMEL E TIRAS DE FRANGO',
      'MORANGO',
      'CHOPP BRAHMA HAPPY HOUR',
    ])
  })

  it('selects rows and ignores the selected ones', async () => {
    // Sales 17 · case 06
    const view = mountTable(pairingProducts())

    await check(rowOf(view, 'CHOPP'))
    await check(rowOf(view, 'MORANGO'))

    const bar = view.get('[data-part="selection-bar"]')
    expect(bar.text()).toContain('2 produtos selecionados')
    await buttonIn(bar, 'Ignorar selecionados').trigger('click')
    const [chosen] = view.findComponent(PairingTable).emitted('ignoreMany')![0]! as [PairingProduct[], boolean]
    expect(chosen.map((product) => product.key).sort()).toEqual(['1038', '2093'])

    await buttonIn(bar, 'Limpar seleção').trigger('click')
    expect(view.find('[data-part="selection-bar"]').exists()).toBe(false)
  })

  it('selects a whole group and the whole page', async () => {
    // Sales 17 · case 07
    const view = mountTable(pairingProducts())

    await check(view.findAll('tbody tr[data-part="group"]')[0]!)
    expect(view.get('[data-part="selection-bar"]').text()).toContain('4 produtos selecionados')

    await check(view.get('thead'))
    expect(view.get('[data-part="selection-bar"]').text()).toContain('5 produtos selecionados')
    await check(view.get('thead'))
    expect(view.find('[data-part="selection-bar"]').exists()).toBe(false)
  })

  it('clears the selection on another tab or a search', async () => {
    // Sales 17 · case 08
    const view = mountTable(pairingProducts())
    await check(rowOf(view, 'CHOPP'))

    view.getComponent(BaseInput).vm.$emit('update:modelValue', 'calabresa')
    await flushPromises()
    expect(view.find('[data-part="selection-bar"]').exists()).toBe(false)

    view.getComponent(BaseInput).vm.$emit('update:modelValue', '')
    await flushPromises()
    await check(rowOf(view, 'CHOPP'))
    view.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'paired')
    await flushPromises()
    view.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'pending')
    await flushPromises()
    expect(view.find('[data-part="selection-bar"]').exists()).toBe(false)
  })

  it('offers "Ignorar restantes" with every pending row, and hides it without any', async () => {
    // Sales 17 · case 09
    const view = mountTable(pairingProducts())
    const rest = view.findAll('button').find((button) => button.text().startsWith('Ignorar restantes'))!

    expect(rest.text()).toBe('Ignorar restantes (5)')
    await rest.trigger('click')
    const [rows, isRest] = view.findComponent(PairingTable).emitted('ignoreMany')![0]! as [PairingProduct[], boolean]
    expect([rows.length, isRest]).toEqual([5, true])
    view.unmount()

    const none = mountTable([pairingProduct({ status: 'ignored' })])
    expect(none.findAll('button').some((button) => button.text().startsWith('Ignorar restantes'))).toBe(false)
  })

  it('ignores a row by its own button', async () => {
    // Sales 17 · case 10
    const view = mountTable(pairingProducts())

    await buttonIn(rowOf(view, 'CHOPP'), 'Ignorar').trigger('click')

    expect(view.findComponent(PairingTable).emitted('ignore')![0]![0]).toMatchObject({ key: '1038' })
  })

  it('shows a resolved row as a tag with its actions apart', async () => {
    // Sales 17 · case 11 (D8: "Trocar" opens the picker and "Cancelar" closes it)
    const view = mountTable(pairingProducts())
    const tabs = view.getComponent(BaseSegmentedControl)

    tabs.vm.$emit('update:modelValue', 'paired')
    await flushPromises()
    const pizza = rowOf(view, 'PIZZA MARGHERITA')
    expect(pizza.get('[data-part="target"]').text()).toBe('Ficha REC-020 · Pizza Margherita G')
    expect(pizza.get('[data-part="row-actions"]').findAll('button').map((button) => button.text())).toEqual(['Trocar', 'Desfazer'])
    await buttonIn(pizza, 'Trocar').trigger('click')
    expect(rowOf(view, 'PIZZA MARGHERITA').find('[data-part="picker"]').exists()).toBe(true)
    await buttonIn(rowOf(view, 'PIZZA MARGHERITA'), 'Cancelar').trigger('click')
    expect(rowOf(view, 'PIZZA MARGHERITA').find('[data-part="picker"]').exists()).toBe(false)

    tabs.vm.$emit('update:modelValue', 'ignored')
    await flushPromises()
    const risotto = rowOf(view, 'RISOTTO')
    expect(risotto.get('[data-part="target"]').text()).toBe('Ignorado não baixa estoque')
    await buttonIn(risotto, 'Desfazer').trigger('click')
    expect(view.findComponent(PairingTable).emitted('unlink')![0]![0]).toMatchObject({ key: '1066' })
  })
})

const names = (view: VueWrapper) => view.findAll('tbody tr:not([data-part="group"])').map((row) => row.get('[data-part="product-name"]').text())
const rowOf = (view: VueWrapper, name: string) => view.findAll('tbody tr:not([data-part="group"])').find((row) => row.text().includes(name))!
const buttonIn = (parent: Pick<DOMWrapper<Element>, 'findAll'>, text: string) => parent.findAll('button').find((button) => button.text() === text)!

async function check(parent: Pick<DOMWrapper<Element>, 'get'>) {
  const box = parent.get('input[type="checkbox"]')
  ;(box.element as HTMLInputElement).checked = !(box.element as HTMLInputElement).checked
  await box.trigger('change')
  await flushPromises()
}

