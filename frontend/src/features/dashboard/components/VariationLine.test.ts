import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { FINANCIAL_READY } from '../fixtures'

import VariationLine from './VariationLine.vue'

describe('VariationLine', () => {
  it('shows the percent with the arrow, in neutral color, and says the direction to screen readers', () => {
    // Dashboard 08 §12, case 5
    const wrapper = mount(VariationLine, { props: { variation: FINANCIAL_READY.top!.cmv.variation, label: 'vs. ciclo anterior' } })

    expect(wrapper.text()).toContain('4,7% · vs. ciclo anterior')
    expect(wrapper.attributes('aria-label')).toBe('subiu 4,7% em relação ao ciclo anterior')
    expect(wrapper.classes().join(' ')).not.toMatch(/text-(danger|success|amber)/)
  })

  it('a zero base shows the difference in R$', () => {
    const variation = { previous: '0.00', change_percent: null, difference: '120.00', direction: 'up' as const }
    expect(mount(VariationLine, { props: { variation, label: 'vs. ciclo anterior' } }).text()).toContain('R$ 120,00')
  })

  it('without a variation, shows the reason; the "without value" one in amber', () => {
    // Dashboard 08 §12, case 6
    expect(mount(VariationLine, { props: { noComparison: 'first_cycle', label: 'x' } }).text()).toBe('Sem comparação · primeiro ciclo')
    const losses = mount(VariationLine, { props: { noComparison: 'without_value', withoutValueCount: 2, label: 'x' } })
    expect(losses.text()).toBe('Sem comparação · 2 sem valor')
    expect(losses.classes()).toContain('text-amber')
  })
})
