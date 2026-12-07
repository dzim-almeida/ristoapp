import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { CONTEXT_8_CYCLES, FINANCIAL_READY } from '../fixtures'

import CmvCycleCard from './CmvCycleCard.vue'

const cmv = FINANCIAL_READY.cmv!

describe('CmvCycleCard', () => {
  it('shows the value, the previous cycle, the cut days and the calculation', () => {
    // Dashboard 08 §12, case 11
    const wrapper = mount(CmvCycleCard, { props: { cmv, cycles: CONTEXT_8_CYCLES.cycles } })

    expect(wrapper.text()).toContain('R$ 13.400,00')
    expect(wrapper.text()).toContain('ciclo anterior: R$ 12.800,00')
    expect(wrapper.text()).toContain('no corte de 22/11')
    expect(wrapper.text()).toContain('no corte de 29/11')
    expect(wrapper.text()).toContain('= CMV Real')
  })

  it('the terms add up to the value: opening + purchases − closing = CMV', () => {
    // Dashboard 08 §12, case 12
    const { opening_value, purchases_value, closing_value } = cmv.calculation
    const cents = (value: string) => Math.round(Number(value) * 100)

    expect(cents(opening_value) + cents(purchases_value) - cents(closing_value)).toBe(cents(cmv.value))
  })

  it('shows the initial balances only when above zero', () => {
    const withBalances = { ...cmv, calculation: { ...cmv.calculation, initial_balances_value: '350.00' } }

    expect(mount(CmvCycleCard, { props: { cmv, cycles: CONTEXT_8_CYCLES.cycles } }).text()).not.toContain('Saldos iniciais')
    expect(mount(CmvCycleCard, { props: { cmv: withBalances, cycles: CONTEXT_8_CYCLES.cycles } }).text()).toContain('+ Saldos iniciais')
  })

  it('a negative CMV says it is a surplus, and a revision shows its day', () => {
    // Dashboard 08 §12, cases 13 and 14
    const negative = { ...cmv, value: '-120.00' }
    const revised = { ...cmv, revision: { at: new Date(2026, 10, 10, 12).toISOString(), reason: 'erro de pesagem', count: 1 } }

    expect(mount(CmvCycleCard, { props: { cmv: negative, cycles: CONTEXT_8_CYCLES.cycles } }).text()).toContain('-R$ 120,00')
    expect(mount(CmvCycleCard, { props: { cmv: negative, cycles: CONTEXT_8_CYCLES.cycles } }).text()).toContain('Sobra maior que o consumo do ciclo')
    expect(mount(CmvCycleCard, { props: { cmv: revised, cycles: CONTEXT_8_CYCLES.cycles } }).text()).toContain('revisado em 10/11')
  })
})
