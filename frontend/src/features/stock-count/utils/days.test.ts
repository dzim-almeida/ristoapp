// Tests of utils/days.ts.
import { describe, expect, it } from 'vitest'

import { NOW } from '@/features/stock-count/test-support/fixtures'

import { formatDay, formatTime, localToday, periodDays } from './days'

// NOW is Tuesday 24/11/2026, 10:00 in São Paulo
describe('days and times', () => {
  it('reads today in São Paulo, not in UTC', () => {
    expect(localToday(NOW)).toBe('2026-11-24')
    // 01:00 UTC on the 25th is still the 24th in São Paulo
    expect(localToday(new Date('2026-11-25T01:00:00Z'))).toBe('2026-11-24')
  })

  it('formats a day and a time', () => {
    // Stock-Count 07 · case 05 (the real 2026 calendar: 24/11 is a Tuesday)
    expect(formatDay('2026-11-24', NOW)).toBe('Hoje')
    expect(formatDay('2026-11-25', NOW)).toBe('Qua 25/11')
    expect(formatDay('2026-11-17', NOW)).toBe('Ter 17/11')
    expect(formatTime('08:30:00')).toBe('08:30')
    expect(formatTime('07:05')).toBe('07:05')
  })

  it('turns a period into days', () => {
    expect(periodDays(null, NOW)).toEqual({ dateFrom: null, dateTo: null })
    expect(periodDays('today', NOW)).toEqual({ dateFrom: '2026-11-24', dateTo: '2026-11-24' })
    expect(periodDays('week', NOW)).toEqual({ dateFrom: '2026-11-23', dateTo: '2026-11-24' })
    expect(periodDays('month', NOW)).toEqual({ dateFrom: '2026-11-01', dateTo: '2026-11-24' })
    expect(periodDays('last-30', NOW)).toEqual({ dateFrom: '2026-10-26', dateTo: '2026-11-24' })
  })
})
