import { describe, expect, it } from 'vitest'

import {
  formatAbsoluteMoney,
  formatSignedQuantity,
  formatUnitCost,
  movementsNoun,
  periodRange,
  reversalsText,
  todayText,
} from './utils'

const local = (year: number, month: number, day: number) => new Date(year, month - 1, day).toISOString()
const NOW = new Date(2026, 9, 13, 15, 0)

describe('periodRange', () => {
  it('takes today from 00:00 to 00:00 of tomorrow, in the browser time zone', () => {
    // Transactions 05 · case 02
    expect(periodRange('hoje', NOW)).toEqual({ createdFrom: local(2026, 10, 13), createdTo: local(2026, 10, 14) })
  })

  it('takes the last 7 days, the month and a custom period, end exclusive', () => {
    // Transactions 05 · case 03
    expect(periodRange('7-dias', NOW)).toEqual({ createdFrom: local(2026, 10, 7), createdTo: local(2026, 10, 14) })
    expect(periodRange('mes', NOW)).toEqual({ createdFrom: local(2026, 10, 1), createdTo: local(2026, 10, 14) })
    expect(periodRange('personalizado', NOW, { from: '2026-10-01', to: '2026-10-13' })).toEqual({
      createdFrom: local(2026, 10, 1),
      createdTo: local(2026, 10, 14),
    })
  })

  it('gives today as YYYY-MM-DD', () => {
    expect(todayText(NOW)).toBe('2026-10-13')
  })
})

describe('formatting', () => {
  it('shows the sign of the quantity and the absolute value', () => {
    expect(formatSignedQuantity('15.000', 'kg')).toBe('+15 kg')
    expect(formatSignedQuantity('-2.450', 'kg')).toBe('-2,45 kg')
    expect(formatAbsoluteMoney('-924.04')).toBe('R$ 924,04')
    expect(formatAbsoluteMoney(null)).toBe('—')
    expect(formatUnitCost('100.0000', 'kg')).toBe('R$ 100,00 / kg')
    expect(formatUnitCost('0.0899', 'g')).toBe('R$ 0,0899 / g')
  })

  it('agrees the nouns with the count', () => {
    expect(movementsNoun(1)).toBe('movimentação')
    expect(movementsNoun(2)).toBe('movimentações')
    expect(reversalsText(1)).toBe('1 estorno')
    expect(reversalsText(12)).toBe('12 estornos')
  })
})
