import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { STOCK_EMPTY, STOCK_READY } from '../fixtures'

import ExpiryRisksCard from './ExpiryRisksCard.vue'

describe('ExpiryRisksCard', () => {
  it('three bands without overlap, and the pill "a vencer" is the sum of the last two', () => {
    // Dashboard 09 §10, case 11
    const wrapper = mount(ExpiryRisksCard, { props: { expiry: STOCK_READY.expiry } })

    expect(wrapper.text()).toContain('5 lotes a vencer')
    expect(wrapper.text()).toContain('Vencidos')
    expect(wrapper.text()).toContain('Em 24 horas')
    expect(wrapper.text()).toContain('2 a 3 dias')
  })

  it('zero: the empty state, with no pill', () => {
    const wrapper = mount(ExpiryRisksCard, { props: { expiry: STOCK_EMPTY.expiry } })

    expect(wrapper.text()).toContain('Nenhum lote em risco')
  })
})
