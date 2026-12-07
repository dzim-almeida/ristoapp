import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { CONTEXT_8_CYCLES, FINANCIAL_READY } from '../fixtures'

import LossesByCause from './LossesByCause.vue'

const losses = FINANCIAL_READY.losses!

describe('LossesByCause', () => {
  it('shows the total with cents, the causes in the order of the answer, and the note on colors', () => {
    // Dashboard 08 §12, case 17
    const wrapper = mount(LossesByCause, { props: { losses, cycles: CONTEXT_8_CYCLES.cycles } })

    expect(wrapper.text()).toContain('R$ 640,00')
    expect(wrapper.text().indexOf('Vencido')).toBeLessThan(wrapper.text().indexOf('Estragou'))
    expect(wrapper.text()).toContain('Descarte da contagem')
    expect(wrapper.text()).toContain('Cores identificam causas, não gravidade.')
  })

  it('a category with zero value is left out of the bar but stays in the list', () => {
    const withZero = { ...losses, by_category: [...losses.by_category, { category: 'dropped', value: '0.00', lines: 1, without_value_count: 0 }] }
    const wrapper = mount(LossesByCause, { props: { losses: withZero, cycles: CONTEXT_8_CYCLES.cycles } })

    expect(wrapper.findAll('[title^="Queda ou quebra"]')).toHaveLength(0)
    expect(wrapper.text()).toContain('Queda ou quebra')
  })

  it('warns about the old losses without value, in the singular and the plural', () => {
    // Dashboard 08 §12, case 18
    const one = mount(LossesByCause, { props: { losses: { ...losses, without_value_count: 1 }, cycles: CONTEXT_8_CYCLES.cycles } })
    const many = mount(LossesByCause, { props: { losses: { ...losses, without_value_count: 3 }, cycles: CONTEXT_8_CYCLES.cycles } })

    expect(one.text()).toContain('1 perda antiga, sem valor, fica fora do total')
    expect(many.text()).toContain('3 perdas antigas, sem valor, ficam fora do total')
  })

  it('an unknown cause is shown as "Outras causas"', () => {
    const unknown = { ...losses, by_category: [{ category: 'novel_cause', value: '10.00', lines: 1, without_value_count: 0 }] }

    expect(mount(LossesByCause, { props: { losses: unknown, cycles: CONTEXT_8_CYCLES.cycles } }).text()).toContain('Outras causas')
  })
})
