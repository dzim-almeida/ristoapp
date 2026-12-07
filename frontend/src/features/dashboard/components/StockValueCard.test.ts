import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { STOCK_READY } from '../fixtures'

import StockValueCard from './StockValueCard.vue'

const value = STOCK_READY.value

describe('StockValueCard', () => {
  it('shows the total in the donut, the legend with value and share, and the cost coverage', () => {
    // Dashboard 09 §10, cases 4 and 6
    const wrapper = mount(StockValueCard, { props: { value } })

    expect(wrapper.text()).toContain('R$ 48.000,00')
    expect(wrapper.text()).toContain('Proteínas')
    expect(wrapper.text()).toContain('R$ 16.800,00 · 35%')
    expect(wrapper.text()).toContain('2 com saldo sem custo, fora do valor')
  })

  it('more than five categories: the four biggest and "Outras categorias" with the sum', () => {
    // Dashboard 09 §10, case 5
    const many = {
      ...value,
      categories: [
        ...value.categories,
        { category_id: '9a0b1c2d-3e4f-4a5b-8c6d-000000000009', name: 'Limpeza', value: '1000.00', share_percent: '2.0', items_with_balance: 1, items_without_cost: 0 },
        { category_id: '9a0b1c2d-3e4f-4a5b-8c6d-000000000010', name: 'Descartáveis', value: '400.00', share_percent: '0.5', items_with_balance: 1, items_without_cost: 0 },
      ],
    }
    const wrapper = mount(StockValueCard, { props: { value: many } })

    expect(wrapper.text()).toContain('Outras categorias')
    expect(wrapper.text()).toContain('R$ 5.000,00')
    expect(wrapper.text()).not.toContain('Limpeza')
  })

  it('no stock: the empty state', () => {
    expect(mount(StockValueCard, { props: { value: { ...value, categories: [] } } }).text()).toContain('Nenhum insumo com saldo')
  })
})
