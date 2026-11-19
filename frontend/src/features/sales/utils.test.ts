import { describe, expect, it } from 'vitest'

import { POSTINGS, posting } from './fixtures'
import {
  daysAgoLabel,
  formatDateTime,
  formatDay,
  formatPercent,
  formatPeriod,
  formatShortPeriod,
  originLabel,
  periodStart,
  shortfallLabel,
} from './utils'

describe('sales utils', () => {
  it('writes periods, days and instants as the frame', () => {
    // Sales 10 · case 03
    expect(formatPeriod('2026-11-03', '2026-11-09')).toBe('03/11 a 09/11/2026')
    expect(formatPeriod('2025-12-29', '2026-01-04')).toBe('29/12/2025 a 04/01/2026')
    expect(formatShortPeriod('2026-11-03', '2026-11-09')).toBe('03/11 a 09/11')
    expect(formatDay('2026-11-09')).toBe('09/11/2026')
    expect(formatDateTime('2026-11-10T12:12:00Z')).toMatch(/^10\/11\/2026 · \d{2}:12$/)
  })

  it('rounds percentages to whole numbers', () => {
    // Sales 10 · case 03 (D6)
    expect(formatPercent('92.0')).toBe('92%')
    expect(formatPercent('88.4')).toBe('88%')
    expect(formatPercent('99.5')).toBe('100%')
    expect(formatPercent(null)).toBe('—')
  })

  it('names the origin and the shortfalls of a line', () => {
    // Sales 10 · case 03
    expect(POSTINGS.map(originLabel).slice(0, 3)).toEqual(['Excel · 169 produtos', 'CSV · 171 produtos', 'Manual · 12 itens'])
    expect(originLabel(posting({ source: 'manual', file_format: null, products_count: 1 }))).toBe('Manual · 1 item')
    expect(originLabel(posting({ file_format: 'csv', products_count: 1 }))).toBe('CSV · 1 produto')
    expect(shortfallLabel(3)).toBe('3 com divergência')
    expect(shortfallLabel(0)).toBe('sem divergência')
    expect(daysAgoLabel(1)).toBe('há 1 dia')
    expect(daysAgoLabel(9)).toBe('há 9 dias')
  })

  it('turns a period of the filter into its first instant, in UTC', () => {
    const now = new Date('2026-11-19T15:30:00Z')

    expect(periodStart(null, now)).toBeNull()
    expect(periodStart('mes', now)).toBe('2026-11-01T00:00:00.000Z')
    expect(periodStart('30-dias', now)).toBe('2026-10-20T00:00:00.000Z')
    expect(periodStart('90-dias', now)).toBe('2026-08-21T00:00:00.000Z')
  })
})
