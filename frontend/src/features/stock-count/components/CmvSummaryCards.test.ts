import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import type { CmvCycles, PeriodSales } from '../schemas/cmv.schema'
import { CMV_CYCLES, CYCLES } from '../test-support/fixtures'
import CmvSummaryCards from './CmvSummaryCards.vue'

let wrapper: VueWrapper | undefined
afterEach(() => wrapper?.unmount())

const EVERY: PeriodSales = { cycles_used: 3, cmv: '2886.65', revenue: '11200.00', cmv_percent: '28.40', covered_percent: '92.0' }

function cards(sales: PeriodSales | null) {
  wrapper?.unmount()
  const cmv: CmvCycles = { ...CMV_CYCLES, cycles: CYCLES, sales }
  wrapper = mount(CmvSummaryCards, { props: { cmv } })
  return wrapper
}
const text = (part: string) => wrapper!.find(`[data-part="${part}"]`).text().replace(/\s+/g, ' ')
const has = (part: string) => wrapper!.find(`[data-part="${part}"]`).exists()

describe('CmvSummaryCards, the CMV % of the period (Stock-Count 61 · case 15)', () => {
  it('has the three cards of today without the sales', () => {
    cards(null)
    expect(wrapper!.findAll('dt').map((node) => node.text())).toEqual(['CMV do período', 'Ciclos fechados', 'Revisados'])
    expect(has('cmv-period-percent')).toBe(false)
  })

  it('shows the percent with the revenue and how much of it has a recipe, with every cycle', () => {
    cards(EVERY)
    expect(wrapper!.findAll('dt').map((node) => node.text()).at(-1)).toBe('CMV % do período')
    expect(text('period-percent')).toBe('28,4%')
    expect(text('period-note')).toBe('R$ 11.200,00 de faturamento · 92% com ficha ou revenda')
    expect(has('period-partial')).toBe(false)
  })

  it('says how many cycles entered, and their CMV, when some are out', () => {
    cards({ ...EVERY, cycles_used: 2, cmv: '2125.45' })
    expect(text('period-percent')).toBe('28,4%')
    expect(text('period-partial')).toBe('Calculado com 2 de 3 ciclos: R$ 2.125,45 de CMV. Os outros não têm faturamento confiável.')
  })

  it('has no percent without a reliable cycle, or with no revenue', () => {
    cards({ cycles_used: 0, cmv: null, revenue: null, cmv_percent: null, covered_percent: null })
    expect([text('period-percent'), text('period-note')]).toEqual(['—', 'Nenhum ciclo do período tem faturamento confiável.'])
    cards({ cycles_used: 2, cmv: '10.00', revenue: '0.00', cmv_percent: null, covered_percent: null })
    expect([text('period-percent'), text('period-note')]).toEqual(['—', 'Sem faturamento no período'])
  })
})
