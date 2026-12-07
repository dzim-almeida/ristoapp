import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { SALES_MENU_READY } from '../fixtures'

import MenuCostsCard from './MenuCostsCard.vue'

describe('MenuCostsCard', () => {
  it('shows the five dishes in the order of the answer, with the cost, the price, the profit and the CMV% badge', () => {
    // Dashboard 10 §9, case 4
    const wrapper = mount(MenuCostsCard, { props: { menu: SALES_MENU_READY.menu_costs } })

    expect(wrapper.text()).toContain('Ficha atual')
    expect(wrapper.text()).toContain('40,9% · Alerta')
    expect(wrapper.text()).toContain('34,9% · Equilibrado')
    expect(wrapper.text()).toContain('22,1% · Lucrativo')
    expect(wrapper.text()).toContain('R$ 45,00')
    expect(wrapper.text().indexOf('Risoto')).toBeLessThan(wrapper.text().indexOf('Picanha'))
  })

  it('a dish with an ingredient without cost has the icon and the footer counts them', () => {
    // Dashboard 10 §9, case 5
    const wrapper = mount(MenuCostsCard, { props: { menu: SALES_MENU_READY.menu_costs } })

    expect(wrapper.find('[aria-label="Custo incompleto"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('1 ficha com custo incompleto')
  })

  it('no dish with a price: the empty state', () => {
    const wrapper = mount(MenuCostsCard, { props: { menu: { total_dishes: 0, missing_cost_count: 0, dishes: [] } } })

    expect(wrapper.text()).toContain('Nenhuma ficha com preço')
  })
})
