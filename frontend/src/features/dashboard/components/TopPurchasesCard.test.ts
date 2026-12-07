import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { CONTEXT_8_CYCLES, PURCHASES_EMPTY, PURCHASES_READY } from '../fixtures'

import TopPurchasesCard from './TopPurchasesCard.vue'

describe('TopPurchasesCard', () => {
  it('shows the total of the cycle and the five largest purchases, the biggest first', () => {
    // Dashboard 12 §9, case 2
    const wrapper = mount(TopPurchasesCard, { props: { purchases: PURCHASES_READY.purchases, cycles: CONTEXT_8_CYCLES.cycles } })

    expect(wrapper.text()).toContain('total de R$ 21.000,00')
    expect(wrapper.text()).toContain('estornos descontados')
    expect(wrapper.text().indexOf('Filé mignon')).toBeLessThan(wrapper.text().indexOf('Queijo parmesão'))
  })

  it('no purchase in the cycle: the empty state, with the selector still there', () => {
    const wrapper = mount(TopPurchasesCard, { props: { purchases: PURCHASES_EMPTY.purchases, cycles: CONTEXT_8_CYCLES.cycles } })

    expect(wrapper.text()).toContain('Nenhuma compra neste ciclo')
    expect(wrapper.text()).toContain('Ciclo: 23/11 a 29/11')
  })
})
