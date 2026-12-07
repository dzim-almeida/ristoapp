import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { STOCK_EMPTY, STOCK_READY } from '../fixtures'

import BelowMinimumCard from './BelowMinimumCard.vue'

describe('BelowMinimumCard', () => {
  it('the pill is the total, and the two parts are zeroed and with balance', () => {
    // Dashboard 09 §10, case 9
    const wrapper = mount(BelowMinimumCard, { props: { belowMinimum: STOCK_READY.below_minimum } })

    expect(wrapper.text()).toContain('12 insumos')
    expect(wrapper.text()).toContain('Zerados')
    expect(wrapper.text()).toContain('Com saldo, abaixo do mínimo')
    expect(wrapper.text()).toContain('8')
  })

  it('zero: the empty state, with no pill', () => {
    const wrapper = mount(BelowMinimumCard, { props: { belowMinimum: STOCK_EMPTY.below_minimum } })

    expect(wrapper.text()).toContain('Nenhum insumo abaixo do mínimo')
    expect(wrapper.text()).not.toContain('insumos')
  })
})
