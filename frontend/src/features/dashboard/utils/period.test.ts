import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { EMPTY_PERIODS, NOVEMBER_PERIODS, OPEN_PERIODS } from '../test-support/fixtures'
import type { SelectedPeriod } from '../types'
import { periodDates, periodTitle } from './period'

const NOVEMBER = NOVEMBER_PERIODS.selected
const NO_MONTH = { first_month: null, last_month: null }

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-12-10T12:00:00Z'))
})
afterEach(() => vi.useRealTimers())

describe('the name and the dates of the period', () => {
  // Dashboard 07 · case 11
  it.each<[SelectedPeriod, string, string]>([
    [{ ...NOVEMBER, ...NO_MONTH, period: 'last_cycle', cycles: 1, start_day: '2026-11-09' }, 'Último ciclo', '09/11 a 03/12'],
    [{ ...NOVEMBER, ...NO_MONTH, period: 'last_3_cycles', cycles: 3 }, 'Últimos 3 ciclos', '26/10 a 03/12'],
    [{ ...NOVEMBER, ...NO_MONTH, period: 'last_3_cycles', cycles: 2 }, 'Últimos 2 ciclos', '26/10 a 03/12'],
    [{ ...NOVEMBER, ...NO_MONTH, period: 'custom', cycles: 3, start_day: '2025-12-20' }, 'Personalizado · 3 ciclos', '20/12/2025 a 03/12/2026'],
    [{ ...NOVEMBER, ...NO_MONTH, period: 'custom', cycles: 1 }, 'Personalizado · 1 ciclo', '26/10 a 03/12'],
    [NOVEMBER, 'Novembro · 2 ciclos', '26/10 a 03/12'],
    [{ ...NOVEMBER, first_month: '2025-11', last_month: '2025-11' }, 'Novembro de 2025 · 2 ciclos', '26/10 a 03/12'],
    [EMPTY_PERIODS.selected, 'Setembro · sem ciclo', ''],
    [{ ...NOVEMBER, period: 'last_3_months', first_month: '2026-09', cycles: 6 }, 'Últimos 3 meses · 6 ciclos', '26/10 a 03/12'],
    [{ ...NOVEMBER, ...NO_MONTH, period: 'year', year: 2026, cycles: 22 }, 'Ano 2026 · 22 ciclos', '26/10 a 03/12'],
    [OPEN_PERIODS.selected, 'Ciclo em aberto', 'desde 03/12'],
    [{ ...OPEN_PERIODS.selected, stage: 'first_count' }, 'Ciclo em aberto', 'desde 03/12'],
    [{ ...OPEN_PERIODS.selected, stage: 'no_count', start_day: null, first_count: null, last_count: null }, 'Desde o início do uso', 'até hoje'],
  ])('%#: %s', (selected, title, dates) => {
    expect(periodTitle(selected)).toBe(title)
    expect(periodDates(selected)).toBe(dates)
  })
})
