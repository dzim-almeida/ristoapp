import { describe, expect, it } from 'vitest'

import { axisStep, barHeights, formatCompactMoney, formatSignedPercent } from './utils'

describe('axisStep', () => {
  it('takes the smallest 1, 2 or 5 step whose triple reaches the biggest value', () => {
    // Dashboard 14 §12, case 1: 13.400 → step 5.000, top 15.000
    expect(axisStep(13400)).toBe(5000)
    expect(axisStep(900)).toBe(500)
    expect(axisStep(15000)).toBe(5000)
  })

  it('without a positive value, the step is R$ 1 mil', () => {
    expect(axisStep(0)).toBe(1000)
  })
})

describe('barHeights', () => {
  it('turns the text into the fraction of the top, and a negative value into zero', () => {
    expect(barHeights(['7500.00', '-120.00', '99999.00'], 15000)).toEqual([0.5, 0, 1])
  })
})

describe('formatCompactMoney', () => {
  it('uses the whole value below R$ 1.000 and "mil" from it', () => {
    // Dashboard 14 §12, case 2
    expect(formatCompactMoney('850.00')).toBe('R$ 850')
    expect(formatCompactMoney('12400.00')).toBe('R$ 12,4 mil')
    expect(formatCompactMoney('-120.00')).toBe('-R$ 120')
  })
})

describe('formatSignedPercent', () => {
  it('shows the sign of the variation with the real minus', () => {
    expect(formatSignedPercent('3.3')).toBe('+3,3%')
    expect(formatSignedPercent('-1.5')).toBe('−1,5%')
  })
})
