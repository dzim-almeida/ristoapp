import { type DOMWrapper, flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseInput, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { linkOf, pairingProduct, pairingProducts } from '../fixtures'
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
    expect(view.get('tbody').text()).toContain('Pizza Margherita G · REC-020')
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

    // Sales 19: the suggestion has its column again, with its confidence and its reason
    expect(first.get('[data-part="suggestion"]').text()).toContain('Alta confiança')
    expect(first.get('[data-part="suggestion"]').text()).toContain('Ficha · Nhoque ao Molho Bolonhesa · REC-063')
    expect(first.get('[data-part="quantity"]').text()).toBe('4 un')
    expect(first.get('[data-part="revenue"]').text()).toBe('Sem valor')
    await first.findAll('button').find((button) => button.text() === 'Aceitar')!.trigger('click')
    expect(view.findComponent(PairingTable).emitted('accept')![0]![0]).toMatchObject({ key: '1548' })
    const chopp = view.findAll('tbody tr').find((row) => row.text().includes('CHOPP'))!
    expect(chopp.find('[data-part="suggestion"]').exists()).toBe(false)
    expect(chopp.text()).toContain('Sem sugestão')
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
    // Sales 17 · case 11; Sales 19: three action slots and "Trocar" opens the picker under the row
    const view = mountTable(pairingProducts())
    const tabs = view.getComponent(BaseSegmentedControl)

    tabs.vm.$emit('update:modelValue', 'paired')
    await flushPromises()
    const pizza = rowOf(view, 'PIZZA MARGHERITA')
    expect(pizza.get('[data-part="target"]').text()).toBe('Ficha Pizza Margherita G · REC-020')
    expect(pizza.findAll('[data-part="row-actions"] > *').map((node) => node.text())).toEqual(['', 'Trocar', 'Desfazer'])
    await buttonIn(pizza, 'Trocar').trigger('click')
    const band = view.get('tbody tr[data-part="expanded"]')
    expect(band.find('[data-part="picker"]').exists()).toBe(true)
    await buttonIn(band, 'Cancelar').trigger('click')
    expect(view.find('tbody tr[data-part="expanded"]').exists()).toBe(false)

    tabs.vm.$emit('update:modelValue', 'ignored')
    await flushPromises()
    const risotto = rowOf(view, 'RISOTTO')
    // Sales 21 · case 14: no "não baixa"
    expect(risotto.get('[data-part="target"]').text()).toBe('Ignorado')
    expect(risotto.findAll('[data-part="row-actions"] > *').map((node) => node.text())).toEqual(['', 'Escolher', 'Desfazer'])
    await buttonIn(risotto, 'Desfazer').trigger('click')
    expect(view.findComponent(PairingTable).emitted('unlink')![0]![0]).toMatchObject({ key: '1066' })
  })
})

describe('PairingTable (Sales 19)', () => {
  it('names every column, the actions one included, and the third one by tab', async () => {
    // Sales 19 · case 04
    const view = mountTable(pairingProducts())
    const headers = () => view.findAll('thead th').map((th) => th.text())

    expect(headers().slice(1)).toEqual(['Produto do caixa', 'Qtd.', 'Receita', 'Sugestão do sistema', 'Ações'])
    expect(view.get('thead [data-part="suggestion-help"]').attributes('aria-label')).toBe('Como a sugestão é feita')
    view.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'paired')
    await flushPromises()
    expect(headers()[4]).toBe('Ligado a')
    view.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'ignored')
    await flushPromises()
    expect(headers()[4]).toBe('Situação')
  })

  it('keeps the three action slots: Aceitar first, only with a suggestion', () => {
    // Sales 19 · case 05 (D1, D2)
    const view = mountTable(pairingProducts())
    const slots = (name: string) => rowOf(view, name).findAll('[data-part="row-actions"] > *').map((node) => node.text())

    expect(slots('CALABRESA G')).toEqual(['Aceitar', 'Escolher', 'Ignorar'])
    expect(slots('CHOPP')).toEqual(['', 'Escolher', 'Ignorar'])
    expect(buttonIn(rowOf(view, 'CALABRESA G'), 'Aceitar').classes().join(' ')).toContain('bg-primary')
  })

  it('opens the picker under the row with Escolher, one row at a time', async () => {
    // Sales 19 · case 06 (D4)
    const view = mountTable(pairingProducts())
    const bands = () => view.findAll('tbody tr[data-part="expanded"]')

    await buttonIn(rowOf(view, 'CHOPP'), 'Escolher').trigger('click')
    expect(bands()).toHaveLength(1)
    expect(bands()[0]!.text()).toContain('Ligar CHOPP BRAHMA HAPPY HOUR a uma ficha ou item de revenda')
    expect(bands()[0]!.find('[data-part="picker"]').exists()).toBe(true)

    await buttonIn(rowOf(view, 'MORANGO'), 'Escolher').trigger('click')
    expect(bands()).toHaveLength(1)
    expect(bands()[0]!.text()).toContain('Ligar MORANGO')

    await buttonIn(bands()[0]!, 'Cancelar').trigger('click')
    expect(bands()).toHaveLength(0)
  })

  it('selects paired rows and undoes them in a batch', async () => {
    // Sales 19 · case 07
    const view = mountTable(pairingProducts())
    view.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'paired')
    await flushPromises()

    await check(view.findAll('tbody tr[data-part="group"]')[0]!)
    const bar = view.get('[data-part="selection-bar"]')
    expect(bar.text()).toContain('1 produto selecionado')
    await buttonIn(bar, 'Desfazer selecionados').trigger('click')

    const [rows] = view.findComponent(PairingTable).emitted('undoMany')![0]! as [PairingProduct[]]
    expect(rows.map((product) => product.key)).toEqual(['1577'])
  })

  it('shows the revenue in its own column, or the "Sem valor" tag', () => {
    // Sales 19 · case 08
    const view = mountTable(pairingProducts())

    expect(rowOf(view, 'CHOPP').get('[data-part="revenue"]').text()).toBe('R$ 252,01')
    expect(rowOf(view, 'CHOPP').get('[data-part="quantity"]').text()).toBe('29 un')
    expect(rowOf(view, 'NHOQUE').get('[data-part="revenue"]').text()).toBe('Sem valor')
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

describe('PairingTable after Sales 21', () => {
  it('marks an inactive recipe without saying the sale writes off the stock', async () => {
    // Sales 21 · case 14
    const linked = pairingProduct({ code: '1577', key: '1577', name: 'PIZZA MARGHERITA G', status: 'linked' })
    linked.link = linkOf(linked, { warning: 'RECIPE_INACTIVE' })
    const view = mountTable([linked])
    view.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'paired')
    await flushPromises()

    expect(rowOf(view, 'PIZZA MARGHERITA').text()).toContain('Ficha inativa')
    expect(view.findAllComponents({ name: 'BaseTooltip' }).some((tooltip) => String(tooltip.props('text')).includes('baixa'))).toBe(false)
    expect(document.body.textContent).not.toContain('baixa o estoque')
  })
})
