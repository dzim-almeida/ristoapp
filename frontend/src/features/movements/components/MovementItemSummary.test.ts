import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { movementItem } from '../fixtures'
import MovementItemSummary from './MovementItemSummary.vue'

describe('MovementItemSummary', () => {
  it('shows the balance in a white chip and the costs on one line, as the Figma', () => {
    // Transactions 10 · case 05
    const wrapper = mount(MovementItemSummary, { props: { item: movementItem(), loading: false } })

    const stock = wrapper.get('[data-part="stock"]')
    expect(stock.text()).toBe('45,5 kg')
    expect(stock.classes()).toEqual(expect.arrayContaining(['bg-surface', 'font-bold']))
    expect(wrapper.text()).toContain('Saldo em estoque atual:')
    expect(wrapper.get('[data-part="costs"]').text().replace(/\s+/g, ' ')).toBe(
      'Custo médio: R$ 89,90 / kg · Última compra: R$ 89,90 / kg',
    )
  })

  it('says when the item has no purchase yet', () => {
    // Transactions 10 · case 05
    const wrapper = mount(MovementItemSummary, {
      props: { item: movementItem({ last_purchase_cost: null }), loading: false },
    })

    expect(wrapper.get('[data-part="costs"]').text()).toContain('Última compra: sem compras')
  })

  it('shows the reserved and free stock only when production holds part of it', () => {
    // Transactions 12 · case 06
    const reserved = mount(MovementItemSummary, {
      props: { item: movementItem({ stock: '50.000', reserved_quantity: '45.000', free_quantity: '5.000' }), loading: false },
    })
    const free = mount(MovementItemSummary, { props: { item: movementItem(), loading: false } })

    expect(reserved.get('[data-part="reserved"]').text().replace(/\s+/g, ' ')).toBe('Reservado para produção: 45 kg · Livre: 5 kg')
    expect(free.find('[data-part="reserved"]').exists()).toBe(false)
  })
})
