import { describe, expect, it } from 'vitest'

import {
  balancePercent,
  dayPeriod,
  expiryText,
  formatQuantity,
  openedFor,
  percentBelow,
  readProductionNotice,
} from './utils'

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

describe('expiryText (Production 08 case 2)', () => {
  const now = new Date('2026-11-04T12:00:00Z')
  const at = (minutes: number) => new Date(now.getTime() + minutes * 60_000).toISOString()

  it('tells how long ago an expired lot expired', () => {
    expect(expiryText({ status: 'expired', expires_at: at(-24) }, now)).toBe('venceu há 24 min')
    expect(expiryText({ status: 'expired', expires_at: at(-120) }, now)).toBe('venceu há 2 h')
    expect(expiryText({ status: 'expired', expires_at: at(-3 * 1440) }, now)).toBe('venceu há 3 dias')
  })

  it('tells how long a lot still lasts', () => {
    expect(expiryText({ status: 'expiring', expires_at: at(40) }, now)).toBe('vence em 40 min')
    expect(expiryText({ status: 'expiring', expires_at: at(16 * 60) }, now)).toBe('vence em 16 h')
    expect(expiryText({ status: 'valid', expires_at: at(1440) }, now)).toBe('vence em 1 dia')
    expect(expiryText({ status: 'valid', expires_at: at(2 * 1440 + 30) }, now)).toBe('vence em 2 dias')
  })

  it('says a depleted lot has no balance', () => {
    expect(expiryText({ status: 'depleted', expires_at: at(-120) }, now)).toBe('sem saldo')
  })
})

describe('balancePercent', () => {
  it('is the balance over the initial quantity, from 0 to 100', () => {
    expect(balancePercent('5.000', '10.000')).toBe(50)
    expect(balancePercent('0.000', '15.000')).toBe(0)
    expect(balancePercent('12.000', '10.000')).toBe(100)
    expect(balancePercent('1.000', '0.000')).toBe(0)
  })
})

