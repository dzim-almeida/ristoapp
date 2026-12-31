import { type DOMWrapper, flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { BaseInput, BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { linkOf, pairingProduct, pairingProducts } from '../fixtures'
import type { PairingProduct } from '../types'
import ProductsTable from './ProductsTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
})

/** The window matches these media queries: jsdom has no matchMedia of its own. */
function onScreen(...queries: string[]): void {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: queries.includes(query),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
}
const onDesktop = () => onScreen('(min-width: 1280px)')
const onPhone = () => onScreen('(max-width: 639px)')

async function filterBy(view: VueWrapper, value: 'pending' | 'linked' | 'ignored' | null) {
  view.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Situação')!.vm.$emit('update:modelValue', value)
  await flushPromises()
}

const PICKER = { TargetPicker: { props: ['product'], template: '<div data-part="picker"><input /></div>' } }

function mountTable(products: PairingProduct[], props: Record<string, unknown> = {}, router?: Router) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ProductsTable, { products, ...props })) },
    { attachTo: document.body, global: { stubs: PICKER, plugins: router ? [router] : [] } },
  )
  return wrapper
}

/** The table inside a parent that changes its products, as the page does after saving. */
function mountLive(products: PairingProduct[]) {
  const current = ref(products)
  wrapper = mount(defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(ProductsTable, { products: current.value })) }), {
    attachTo: document.body,
    global: { stubs: PICKER },
  })
  return { view: wrapper, current }
}

/** Pending products, the first without value: more than a page of 20. */
const many = (count = 22) =>
  Array.from({ length: count }, (_, index) =>
    pairingProduct({ code: `C${index}`, key: `C${index}`, name: `PRODUTO ${index}`, no_value: index === 0, revenue: index === 0 ? null : '10.00' }),
  )

describe('ProductsTable', () => {
  it('counts each tab and filters by the search', async () => {
    // Sales 12 · case 08
    const view = mountTable(pairingProducts())
    const select = view.findAllComponents(BaseSelect).find((item) => item.props('label') === 'Situação')!

    expect(select.props('options').map((option: { label: string }) => option.label)).toEqual([
      'Todas as situações',
      'A ligar (5)',
      'Ligados (1)',
      'Ignorados (1)',
    ])
    expect(view.findAll('tbody tr:not([data-part="group"])')).toHaveLength(5)

    view.getComponent(BaseInput).vm.$emit('update:modelValue', 'chopp')
    await flushPromises()
    expect(view.findAll('tbody tr:not([data-part="group"])').map((row) => row.get('[data-part="product-name"]').text())).toEqual([
      'CHOPP BRAHMA HAPPY HOUR',
    ])

    view.getComponent(BaseInput).vm.$emit('update:modelValue', '')
    await filterBy(view, 'linked')
    expect(view.get('tbody').text()).toContain('PIZZA MARGHERITA G')
    expect(view.get('tbody').text()).toContain('Pizza Margherita G · REC-020')
  })

  it('opens the groups and pages twenty rows at a time', async () => {
    // Sales 12 · case 09
    const view = mountTable(many())
    const groups = view.findAll('tbody tr[data-part="group"]').map((row) => row.text())

    expect(groups[0]).toContain('Sem valor de venda')
    expect(groups[0]).toContain('Pode ser brinde ou item de combo. Confira antes de ligar.')
    expect(groups[1]).toContain('Sem sugestão · mais vendidos')
    expect(groups[1]).toContain('Ordenados pelo faturamento, para o mais importante vir primeiro.')
    expect(view.findAll('tbody tr:not([data-part="group"])')).toHaveLength(20)
    expect(view.get('[data-part="range"]').text()).toBe('Exibindo 1 a 20 de 22 produtos')
  })

  it('offers "Aceitar todas" with the high-confidence suggestions, and hides it without any', async () => {
    // Sales 12 · case 10: the review one and the linked one do not count
    const view = mountTable(pairingProducts())
    const all = view.findAll('button').find((button) => button.text().startsWith('Aceitar todas as sugestões'))!

    expect(all.text()).toBe('Aceitar todas as sugestões (3)')
    await all.trigger('click')
    expect(view.findComponent(ProductsTable).emitted('acceptAll')).toHaveLength(1)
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
    expect(view.findComponent(ProductsTable).emitted('accept')![0]![0]).toMatchObject({ key: '1548' })
    const chopp = view.findAll('tbody tr').find((row) => row.text().includes('CHOPP'))!
    expect(chopp.find('[data-part="suggestion"]').exists()).toBe(false)
    expect(chopp.text()).toContain('Sem sugestão')
  })

  it('goes back to the last page that still has rows', async () => {
    // Review of Sales 12: linking the last row of the last page must not leave an empty page
    const products = many()
    const view = mountTable(products)
    await view.findAll('nav button').find((button) => button.text() === '2')!.trigger('click')
    expect(view.findAll('tbody tr:not([data-part="group"])')).toHaveLength(2)

    view.unmount()
    const linked = products.map((product, index) => (index >= 20 ? { ...product, status: 'linked' as const } : product))
    const table = mount(ProductsTable, {
      props: { products },
      global: { stubs: { TargetPicker: true, SuggestionCell: true, BaseTooltip: true } },
    })
    await table.findAll('nav button').find((button) => button.text() === '2')!.trigger('click')
    await table.setProps({ products: linked })
    expect(table.findAll('tbody tr:not([data-part="group"])')).toHaveLength(20)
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
    const [chosen] = view.findComponent(ProductsTable).emitted('ignoreMany')![0]! as [PairingProduct[], boolean]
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

  it('clears the selection on another filter or a search', async () => {
    // Sales 17 · case 08
    const view = mountTable(pairingProducts())
    await check(rowOf(view, 'CHOPP'))

    view.getComponent(BaseInput).vm.$emit('update:modelValue', 'calabresa')
    await flushPromises()
    expect(view.find('[data-part="selection-bar"]').exists()).toBe(false)

    view.getComponent(BaseInput).vm.$emit('update:modelValue', '')
    await flushPromises()
    await check(rowOf(view, 'CHOPP'))
    await filterBy(view, 'linked')
    await filterBy(view, 'pending')
    expect(view.find('[data-part="selection-bar"]').exists()).toBe(false)
  })

  it('offers "Ignorar restantes" with every pending row, and hides it without any', async () => {
    // Sales 17 · case 09
    const view = mountTable(pairingProducts())
    const rest = view.findAll('button').find((button) => button.text().startsWith('Ignorar restantes'))!

    expect(rest.text()).toBe('Ignorar restantes (5)')
    await rest.trigger('click')
    const [rows, isRest] = view.findComponent(ProductsTable).emitted('ignoreMany')![0]! as [PairingProduct[], boolean]
    expect([rows.length, isRest]).toEqual([5, true])
    view.unmount()

    const none = mountTable([pairingProduct({ status: 'ignored' })])
    expect(none.findAll('button').some((button) => button.text().startsWith('Ignorar restantes'))).toBe(false)
  })

  it('ignores a row by its own button', async () => {
    // Sales 17 · case 10
    const view = mountTable(pairingProducts())

    await buttonIn(rowOf(view, 'CHOPP'), 'Ignorar').trigger('click')

    expect(view.findComponent(ProductsTable).emitted('ignore')![0]![0]).toMatchObject({ key: '1038' })
  })

  it('shows a resolved row as a tag with its actions apart', async () => {
    // Sales 17 · case 11; Sales 19: three action slots and "Trocar" opens the picker under the row
    onDesktop()
    const view = mountTable(pairingProducts())

    await filterBy(view, 'linked')
    const pizza = rowOf(view, 'PIZZA MARGHERITA')
    expect(pizza.get('[data-part="target"]').text()).toBe('Ficha · Pizza Margherita G · REC-020')
    expect(pizza.findAll('[data-part="row-actions"] > *').map((node) => node.text())).toEqual(['', 'Trocar', 'Desfazer'])
    await buttonIn(pizza, 'Trocar').trigger('click')
    const band = view.get('tbody tr[data-part="expanded"]')
    expect(band.find('[data-part="picker"]').exists()).toBe(true)
    await buttonIn(band, 'Cancelar').trigger('click')
    expect(view.find('tbody tr[data-part="expanded"]').exists()).toBe(false)

    await filterBy(view, 'ignored')
    const risotto = rowOf(view, 'RISOTTO')
    // Sales 21 · case 14: no "não baixa"
    expect(risotto.get('[data-part="target"]').text()).toBe('Ignorado')
    expect(risotto.findAll('[data-part="row-actions"] > *').map((node) => node.text())).toEqual(['', 'Escolher', 'Desfazer'])
    await buttonIn(risotto, 'Desfazer').trigger('click')
    expect(view.findComponent(ProductsTable).emitted('unlink')![0]![0]).toMatchObject({ key: '1066' })
  })
})

describe('ProductsTable (Sales 19)', () => {
  it('names every column, with the actions after the product below 1280 px', async () => {
    // Sales 19 · case 04; Sales 36 §8.2
    const headers = () => view.findAll('thead th').map((th) => th.text())
    onDesktop()
    let view = mountTable(pairingProducts())

    expect(headers().slice(1)).toEqual(['Produto do caixa', 'Vendido', 'Ligado a', 'Ações'])
    expect(view.get('thead [data-part="suggestion-help"]').attributes('aria-label')).toBe('Como a sugestão é feita')
    await filterBy(view, 'linked')
    expect(view.find('thead [data-part="suggestion-help"]').exists()).toBe(false)
    view.unmount()

    onScreen()
    view = mountTable(pairingProducts())
    expect(headers().slice(1)).toEqual(['Produto do caixa', 'Ações', 'Vendido', 'Ligado a'])
  })

  it('keeps the three action slots: Aceitar first, only with a suggestion', () => {
    // Sales 19 · case 05 (D1, D2)
    onDesktop()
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
    await filterBy(view, 'linked')

    await check(rowOf(view, 'PIZZA MARGHERITA'))
    const bar = view.get('[data-part="selection-bar"]')
    expect(bar.text()).toContain('1 produto selecionado')
    await buttonIn(bar, 'Desfazer selecionados').trigger('click')

    const [rows] = view.findComponent(ProductsTable).emitted('undoMany')![0]! as [PairingProduct[]]
    expect(rows.map((product) => product.key)).toEqual(['1577'])
  })

  it('shows the quantity and the revenue together, or the "Sem valor" tag', () => {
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

describe('ProductsTable after Sales 21', () => {
  it('marks an inactive recipe without saying the sale writes off the stock', async () => {
    // Sales 21 · case 14
    const linked = pairingProduct({ code: '1577', key: '1577', name: 'PIZZA MARGHERITA G', status: 'linked' })
    linked.link = linkOf(linked, { warning: 'RECIPE_INACTIVE' })
    const view = mountTable([linked])
    await filterBy(view, 'linked')

    expect(rowOf(view, 'PIZZA MARGHERITA').text()).toContain('Ficha inativa')
    expect(view.findAllComponents({ name: 'BaseTooltip' }).some((tooltip) => String(tooltip.props('text')).includes('baixa'))).toBe(false)
    expect(document.body.textContent).not.toContain('baixa o estoque')
  })
})

const stubRouter = () =>
  createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: { render: () => null } }],
  })

const INACTIVE = { id: '2a3b4c5d-6e7f-4a8b-9c0d-1e2f3a4b5c99', code: 'REC-099', name: 'Escondidinho', is_active: false }

describe('ProductsTable (Sales 36)', () => {
  it('opens on "A ligar" with pending products and on all without', () => {
    // Sales 36 · case 01
    const pending = mountTable(pairingProducts())
    const value = () => wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Situação')!.props('modelValue')
    expect(value()).toBe('pending')
    pending.unmount()

    mountTable([pairingProduct({ status: 'ignored' })])
    expect(value()).toBeNull()
  })

  it('keeps the filter when its last product is linked, and offers to see all', async () => {
    // Sales 36 · case 02
    const only = pairingProduct({ status: 'suggested' })
    const { view, current } = mountLive([only])

    current.value = [{ ...only, status: 'linked', link: linkOf(only, {}) }]
    await flushPromises()
    expect(view.text()).toContain('Nenhum produto a ligar.')
    expect(view.findAll('tbody tr[data-key]')).toHaveLength(0)

    await buttonIn(view, 'Ver todos').trigger('click')
    expect(names(view)).toEqual(['CALABRESA G'])
  })

  it('takes its part of a mixed selection with each button', async () => {
    // Sales 36 · case 03
    const view = mountTable(pairingProducts(), { initialStatus: null })

    await check(rowOf(view, 'CHOPP'))
    await check(rowOf(view, 'PIZZA MARGHERITA'))

    const bar = view.get('[data-part="selection-bar"]')
    expect(bar.text()).toContain('2 produtos selecionados')
    await buttonIn(bar, 'Ignorar 1').trigger('click')
    await buttonIn(bar, 'Desfazer 1').trigger('click')
    const table = view.findComponent(ProductsTable)
    expect((table.emitted('ignoreMany')![0]![0] as PairingProduct[]).map((product) => product.key)).toEqual(['1038'])
    expect((table.emitted('undoMany')![0]![0] as PairingProduct[]).map((product) => product.key)).toEqual(['1577'])
  })

  it('shows the value, its absence and a value that was not read', () => {
    // Sales 36 · case 04
    const view = mountTable(pairingProducts(), { unreadKeys: ['2093'] })
    const revenue = (name: string) => rowOf(view, name).get('[data-part="revenue"]').text()

    expect(revenue('CHOPP')).toBe('R$ 252,01')
    expect(revenue('NHOQUE')).toBe('Sem valor')
    expect(revenue('MORANGO')).toBe('Valor não lido')
  })

  it('names the inactive dish, with a link to its sheet only where the route exists', async () => {
    // Sales 36 · case 05
    const none = pairingProduct({ name: 'ESCONDIDINHO', inactive_recipe: INACTIVE })
    const review = pairingProducts()[1]!
    const products = [none, { ...review, inactive_recipe: INACTIVE }]
    const router = stubRouter()
    await router.push('/fichas-tecnicas/x')

    let view = mountTable(products, {}, router)
    const bare = rowOf(view, 'ESCONDIDINHO')
    expect(bare.text()).toContain('A ficha Escondidinho está inativa.')
    expect(bare.text()).not.toContain('Sem sugestão')
    const link = bare.get('a')
    expect([link.attributes('href'), link.attributes('target')]).toEqual([`/fichas-tecnicas/${INACTIVE.id}`, '_blank'])
    expect(link.text()).toContain('(abre em nova aba)')
    const reviewed = rowOf(view, 'FETTUCCINE')
    expect(reviewed.find('[data-part="suggestion"]').exists()).toBe(true)
    expect(reviewed.text()).toContain('A ficha Escondidinho está inativa.')
    view.unmount()

    view = mountTable(products)
    expect(rowOf(view, 'ESCONDIDINHO').find('a').exists()).toBe(false)
  })

  it('does every action from the card of a phone', async () => {
    // Sales 36 · case 06
    onPhone()
    const view = mountTable(pairingProducts(), { initialStatus: null })
    const card = (name: string) => view.findAll('[data-part="card"]').find((item) => item.text().includes(name))!
    const table = () => view.findComponent(ProductsTable)

    expect(view.find('table').exists()).toBe(false)
    await buttonIn(card('CALABRESA G'), 'Aceitar').trigger('click')
    expect(table().emitted('accept')![0]![0]).toMatchObject({ key: '774' })
    await buttonIn(card('CHOPP'), 'Ignorar').trigger('click')
    expect(table().emitted('ignore')![0]![0]).toMatchObject({ key: '1038' })
    await buttonIn(card('PIZZA MARGHERITA'), 'Desfazer').trigger('click')
    expect(table().emitted('unlink')![0]![0]).toMatchObject({ key: '1577' })

    await buttonIn(card('PIZZA MARGHERITA'), 'Trocar').trigger('click')
    expect(card('PIZZA MARGHERITA').find('[data-part="card-picker"] [data-part="picker"]').exists()).toBe(true)
    await buttonIn(card('PIZZA MARGHERITA'), 'Cancelar').trigger('click')
    expect(view.find('[data-part="card-picker"]').exists()).toBe(false)

    await check(card('CHOPP'))
    expect(view.get('[data-part="selection-bar"]').text()).toContain('1 produto selecionado')
    await check(view.get('[data-part="select-page"]'))
    expect(view.get('[data-part="selection-bar"]').text()).toContain('7 produtos selecionados')
  })

  it('moves the focus to the next row after a link, and to the filter at the end', async () => {
    // Sales 36 · case 07
    const [first, second] = [pairingProduct({ key: 'a', code: 'a', name: 'UM' }), pairingProduct({ key: 'b', code: 'b', name: 'DOIS' })]
    const { view, current } = mountLive([first!, second!])

    await buttonIn(rowOf(view, 'UM'), 'Ignorar').trigger('click')
    current.value = [{ ...first!, status: 'ignored', link: linkOf(first!, { target_kind: 'ignore' }) }, second!]
    await flushPromises()
    expect(document.activeElement).toBe(rowOf(view, 'DOIS').get('[data-action="pick"]').element)

    await buttonIn(rowOf(view, 'DOIS'), 'Ignorar').trigger('click')
    current.value = current.value.map((product) => ({ ...product, status: 'ignored' as const, link: linkOf(product, { target_kind: 'ignore' }) }))
    await flushPromises()
    expect(document.activeElement?.closest('[data-part="status-filter"]')).not.toBeNull()
  })

  it('puts the focus in the search that "Escolher" opens, and back on it when cancelled', async () => {
    const view = mountTable([pairingProduct({ code: 'C1', key: 'C1', name: 'PRODUTO 1' })])
    const pick = view.get('[data-action="pick"]')
    await pick.trigger('click')
    await flushPromises()
    expect(document.activeElement).toBe(view.get('[data-part="picker"] input').element)

    await view.findAll('button').find((node) => node.text() === 'Cancelar')!.trigger('click')
    await flushPromises()
    expect(document.activeElement).toBe(pick.element)
  })

  it('lists the best sellers first outside "A ligar", the ones without value at the end', () => {
    const product = (code: string, revenue: string | null, quantity = '1.000') =>
      pairingProduct({ code, key: code, name: code, status: 'ignored', revenue, no_value: revenue === null, quantity })
    const view = mountTable([product('SEM 1', null), product('SEM 9', null, '9.000'), product('BARATO', '9.00'), product('CARO', '1100.00')])

    expect(view.findAll('[data-part="product-name"]').map((name) => name.text())).toEqual(['CARO', 'BARATO', 'SEM 9', 'SEM 1'])
  })
})
