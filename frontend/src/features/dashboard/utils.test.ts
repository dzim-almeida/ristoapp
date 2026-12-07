import { describe, expect, it } from 'vitest'

import {
  cleanQuery,
  cyclesPillLabel,
  formatCycleRange,
  formatCycleShort,
  formatDay,
  formatLocalDayMonth,
  formatPercent,
  formatPosition,
  formatSignedMoney,
  noComparisonLabel,
} from './utils'

describe('formatCycleRange', () => {
  it('starts the cycle on the day after the start cut: 22/11 cut shows 23/11 a 29/11/2026', () => {
    // Dashboard 07 §5, case 1
    expect(formatCycleRange('2026-11-22', '2026-11-29')).toBe('23/11 a 29/11/2026')
  })

  it('crosses the month', () => {
    expect(formatCycleRange('2026-11-30', '2026-12-06')).toBe('01/12 a 06/12/2026')
  })

  it('crosses the year', () => {
    expect(formatCycleRange('2026-12-31', '2027-01-06')).toBe('01/01 a 06/01/2027')
  })
})

describe('formatDay', () => {
  it('reads the day from the text, with no time zone', () => {
    expect(formatDay('2026-11-22')).toBe('22/11')
  })
})

describe('formatPosition', () => {
  it('shows the date and the hour of the browser clock', () => {
    // Dashboard 07 §12, case 2 (built in local time, so it holds in any zone)
    expect(formatPosition(new Date(2026, 11, 7, 9, 40).toISOString())).toBe('07/12/2026, 09:40')
  })
})

describe('cyclesPillLabel', () => {
  it.each([
    [8, 'Últimos 8 ciclos'],
    [3, 'Últimos 3 ciclos'],
    [1, 'Último ciclo'],
    [0, 'Nenhuma contagem completa'],
  ])('gives %i cycles the label "%s"', (count, label) => {
    // Dashboard 07 §12, case 3
    expect(cyclesPillLabel(count)).toBe(label)
  })
})

describe('cleanQuery', () => {
  it('drops the keys without value so no "undefined" reaches the URL', () => {
    expect(cleanQuery({ cmv_cycle: undefined, category: 'uuid-1' })).toEqual({ category: 'uuid-1' })
  })
})

describe('formatSignedMoney', () => {
  it('puts the sign before R$', () => {
    expect(formatSignedMoney('120.00')).toBe('R$ 120,00')
    expect(formatSignedMoney('-120.00')).toBe('-R$ 120,00')
  })
})

describe('formatPercent', () => {
  it('shows the percent with a comma and no sign', () => {
    expect(formatPercent('4.7')).toBe('4,7%')
    expect(formatPercent('-3.0')).toBe('3,0%')
  })
})

describe('formatCycleShort', () => {
  it('shows the chip of the cycle, in the same month or across two', () => {
    // Dashboard 08 §12, case 3
    expect(formatCycleShort('2026-11-22', '2026-11-29')).toBe('23–29/11')
    expect(formatCycleShort('2026-11-29', '2026-12-06')).toBe('30/11–06/12')
  })
})

describe('formatLocalDayMonth', () => {
  it('shows the day and month of an instant in the browser clock', () => {
    expect(formatLocalDayMonth(new Date(2026, 10, 10, 15, 0).toISOString())).toBe('10/11')
  })
})

describe('noComparisonLabel', () => {
  it('gives the three reasons of the frames', () => {
    // Dashboard 08 §11, case 4
    expect(noComparisonLabel('first_cycle')).toBe('Sem comparação · primeiro ciclo')
    expect(noComparisonLabel('not_adjacent')).toBe('Sem comparação · ciclo anterior incompleto')
    expect(noComparisonLabel('without_value', 2)).toBe('Sem comparação · 2 sem valor')
    expect(noComparisonLabel('without_value', 0)).toBe('Sem comparação · perdas antigas sem valor')
  })
})
