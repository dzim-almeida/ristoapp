import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { postingItem, postingProduct } from '../fixtures'
import type { PostingDetail } from '../types'
import SoldProductsTable from './SoldProductsTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
})

function onPhone(): void {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: query === '(max-width: 639px)',
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
}

const CHOPP = '00000000-0000-4000-8000-000000000008'
const chopp = postingItem({ item_id: CHOPP, name: 'Chopp claro 350 ml', is_resale: true, unit: 'un' })

type Product = PostingDetail['products'][number]
const product = (position: number, overrides: Partial<Product>) => postingProduct({ position, code: String(position), ...overrides })

const PRODUCTS: Product[] = [
  product(1, { name: 'Pizza de Calabresa G', quantity: '6.500', revenue: '313.89', unit_price: '59.90' }),
  product(2, { name: 'Couvert', quantity: '40.000', revenue: null, unit_price: null, target_kind: 'ignore', recipe_code: null, recipe_name: null }),
  product(3, { name: 'Chopp claro 350 ml', quantity: '19.000', revenue: '5964.11', target_kind: 'resale_item', recipe_code: null, recipe_name: null, item_id: CHOPP }),
  product(4, { name: 'Água sem gás', quantity: '3.000', revenue: null, unit_price: null }),
]

const mountTable = (props: { products?: Product[]; manual?: boolean } = {}) => {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(SoldProductsTable, { products: PRODUCTS, items: [chopp], manual: false, ...props })) },
    { attachTo: document.body },
  )
  return wrapper
}

const rows = () => wrapper!.findAll('tbody tr')
const names = () => rows().map((row) => row.get('[data-part="name"]').text())
const search = async (term: string) => {
  await wrapper!.get('input[type="search"]').setValue(term)
  await flushPromises()
}
const choose = async (destination: string | null) => {
  wrapper!.findComponent(BaseSelect).vm.$emit('update:modelValue', destination)
  await flushPromises()
}

describe('SoldProductsTable', () => {
  it('lists the best sellers first, the ones without value at the end by quantity', () => {
    // Sales 42 · case 01
    mountTable()

    expect(wrapper!.get('caption').text()).toBe('Produtos vendidos')
    expect(wrapper!.findAll('thead th').map((header) => header.text())).toEqual(['Produto', 'Quantidade', 'Preço médio', 'Faturamento', 'Ligado a'])
    expect(names()).toEqual(['Chopp claro 350 ml', 'Pizza de Calabresa G', 'Couvert', 'Água sem gás'])
    const [first, second, third] = rows()
    expect(first!.get('[data-part="code"]').text()).toBe('Código 3')
    expect(second!.get('[data-part="quantity"]').text()).toBe('6,5 un')
    expect(second!.get('[data-part="price"]').text()).toBe('R$ 48,29 / un')
    expect(second!.get('[data-part="revenue"]').text()).toBe('R$ 313,89')
    expect(second!.get('[data-part="share"]').text()).toBe('5% do total')
    expect(first!.get('[data-part="share"]').text()).toBe('95% do total')
    expect(third!.get('[data-part="price"]').text()).toBe('—')
    expect(third!.get('[data-part="revenue"]').text()).toBe('—')
    expect(third!.find('[data-part="share"]').exists()).toBe(false)
  })

  it('says what each product was linked to, with the resale item from the lines of the posting', () => {
    // Sales 42 · case 02
    mountTable({
      products: [
        ...PRODUCTS,
        product(5, { name: 'Refri lata', quantity: '1.000', revenue: '1.00', target_kind: 'resale_item', recipe_code: null, recipe_name: null, item_id: '00000000-0000-4000-8000-000000000099' }),
      ],
    })
    const destinations = Object.fromEntries(
      rows().map((row) => [row.get('[data-part="name"]').text(), row.get('[data-part="destination"]').text()]),
    )

    expect(destinations).toEqual({
      'Chopp claro 350 ml': 'Revenda · Chopp claro 350 ml',
      'Pizza de Calabresa G': 'Ficha · Pizza de Calabresa G · REC-014',
      'Refri lata': 'Item de revenda',
      Couvert: 'Ignorado',
      'Água sem gás': 'Ficha · Pizza de Calabresa G · REC-014',
    })
    expect(wrapper!.find('a').exists()).toBe(false)
  })

  it('filters by destination and searches without accents, on the first page', async () => {
    // Sales 42 · case 03
    const many = Array.from({ length: 45 }, (_, index) =>
      product(index + 10, { name: `Prato ${String(index + 1).padStart(2, '0')}`, revenue: `${100 - index}.00` }),
    )
    mountTable({ products: [...many, ...PRODUCTS] })
    expect(rows()).toHaveLength(20)
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 20 de 49 produtos')

    await search('agua')
    expect(names()).toEqual(['Água sem gás'])

    await search('')
    await choose('resale_item')
    expect(names()).toEqual(['Chopp claro 350 ml'])
    await choose('ignore')
    expect(names()).toEqual(['Couvert'])
    await search('pizza')
    expect(wrapper!.text()).toContain('Nenhum produto encontrado.')
  })

  it('has no value columns in a manual entry, and turns into cards on a phone', async () => {
    // Sales 42 · case 04
    const manual = PRODUCTS.map((row) => ({ ...row, code: null, revenue: null }))
    mountTable({ products: manual, manual: true })
    expect(wrapper!.findAll('thead th').map((header) => header.text())).toEqual(['Produto', 'Quantidade', 'Ligado a'])
    expect(names()).toEqual(['Couvert', 'Chopp claro 350 ml', 'Pizza de Calabresa G', 'Água sem gás'])
    expect(wrapper!.find('[data-part="code"]').exists()).toBe(false)
    wrapper!.unmount()

    onPhone()
    mountTable()
    const card = wrapper!.findAll('[data-part="card"]')[1]!
    expect(wrapper!.find('table').exists()).toBe(false)
    expect(card.text()).toContain('Pizza de Calabresa G')
    expect(card.text()).toContain('Código 1')
    expect(card.findAll('dt').map((term) => term.text())).toEqual(['Quantidade', 'Preço médio', 'Faturamento', 'Ligado a'])
    expect(card.get('[data-part="price"]').text()).toBe('R$ 48,29 / un')
  })
})
