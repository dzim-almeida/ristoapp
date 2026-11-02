import { describe, expect, it } from 'vitest'

import { dayPeriod, formatQuantity, openedFor, percentBelow, readProductionNotice } from './utils'

const NOW = new Date('2026-10-29T18:00:00Z')
const ago = (minutes: number) => new Date(NOW.getTime() - minutes * 60_000).toISOString()

describe('openedFor', () => {
  it('tells how long a pending order has been open', () => {
    // Production 04 · case 04
    expect(openedFor(ago(10), NOW)).toBe('aberta agora')
    expect(openedFor(ago(120), NOW)).toBe('aberta há 2 h')
    expect(openedFor(ago(26 * 60), NOW)).toBe('aberta há 1 dia')
    expect(openedFor(ago(3 * 24 * 60), NOW)).toBe('aberta há 3 dias')
  })
})

describe('dayPeriod', () => {
  it('takes today from 00:00 to 00:00 of tomorrow, in the browser time zone', () => {
    // Production 04 · case 05: in −03:00 these are 2026-10-29T00:00−03:00 and 2026-10-30T00:00−03:00
    const local = (day: number) => new Date(2026, 9, day).toISOString()

    expect(dayPeriod(new Date(2026, 9, 29, 15, 0))).toEqual({ dayFrom: local(29), dayTo: local(30) })
  })
})

describe('formatQuantity', () => {
  it('uses a comma, no trailing zeros and L for liters', () => {
    // Production 04 · case 06
    expect(formatQuantity('0.750', 'kg')).toBe('0,75 kg')
    expect(formatQuantity('15.000', 'l')).toBe('15 L')
  })
})

describe('readProductionNotice and percentBelow', () => {
  it('reads the notice of history.state once and the percent of the badge', () => {
    expect(readProductionNotice({ productionNotice: '2 ordens criadas: OP-2026-085, OP-2026-086' })).toBe(
      '2 ordens criadas: OP-2026-085, OP-2026-086',
    )
    expect(readProductionNotice({ productionNotice: undefined })).toBeNull()
    expect(readProductionNotice(null)).toBeNull()
    expect(percentBelow('-30.00')).toBe('30')
  })
})
