import { describe, expect, it } from 'vitest'

import {
  balancePercent,
  dayPeriod,
  expiryText,
  formatQuantity,
  joinLabels,
  openedFor,
  portionShortcuts,
  portioningSummary,
  portionUnits,
  predictedExpiry,
  quantityShortcuts,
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

describe('separation shortcuts (Production 09 D3, case 11)', () => {
  it('offers 2, 5 and 10 portions that fit and "Todas"', () => {
    expect(portionShortcuts(4)).toEqual([{ count: 2, label: '2 porções' }, { count: 4, label: 'Todas · 4' }])
    expect(portionShortcuts(12)).toEqual([
      { count: 2, label: '2 porções' },
      { count: 5, label: '5 porções' },
      { count: 10, label: '10 porções' },
      { count: 12, label: 'Todas · 12' },
    ])
    expect(portionShortcuts(2)).toEqual([{ count: 2, label: 'Todas · 2' }])
    expect(portionShortcuts(0)).toEqual([])
  })

  it('offers 2, 5 and 10 of the unit that fit and "Tudo" on a whole lot', () => {
    expect(quantityShortcuts('7.500', 'l')).toEqual([
      { quantity: '2', label: '2 L' },
      { quantity: '5', label: '5 L' },
      { quantity: '7.500', label: 'Tudo · 7,5 L' },
    ])
    expect(quantityShortcuts('1.000', 'kg')).toEqual([{ quantity: '1.000', label: 'Tudo · 1 kg' }])
    expect(quantityShortcuts('0.000', 'kg')).toEqual([])
  })

  it('joins labels with commas and "e"', () => {
    expect(joinLabels(['Porção 2'])).toBe('Porção 2')
    expect(joinLabels(['Porção 2', 'Porção 3'])).toBe('Porção 2 e Porção 3')
    expect(joinLabels(['Porção 1', 'Porção 2', 'Restante'])).toBe('Porção 1, Porção 2 e Restante')
  })
})

describe('portioning of a completion (Production 10, cases 2 to 4)', () => {
  it('offers the units of the same dimension as the order', () => {
    expect(portionUnits('l')).toEqual(['l', 'ml'])
    expect(portionUnits('kg')).toEqual(['kg', 'g'])
    expect(portionUnits('un')).toEqual(['un'])
  })

  it('counts one label for the whole lot', () => {
    expect(portioningSummary('9.500', 'l', { kind: 'whole' })).toEqual({ labels: 1, text: 'Lote inteiro', remainder: null, error: null })
  })

  it('counts the portions and the remainder', () => {
    expect(portioningSummary('9.500', 'l', { kind: 'portions', quantity: '2', unit: 'l', count: 4 })).toEqual({
      labels: 5,
      text: '4 porções de 2 L + restante de 1,5 L',
      remainder: '1.500',
      error: null,
    })
    expect(portioningSummary('8.000', 'l', { kind: 'portions', quantity: '2', unit: 'l', count: 4 })).toMatchObject({
      labels: 4,
      text: '4 porções de 2 L',
      remainder: null,
    })
    expect(portioningSummary('2.000', 'l', { kind: 'portions', quantity: '500', unit: 'ml', count: 3 })).toMatchObject({
      labels: 4,
      text: '3 porções de 500 ml + restante de 0,5 L',
    })
  })

  it('refuses portions above the yield and more than 50 labels', () => {
    expect(portioningSummary('9.500', 'l', { kind: 'portions', quantity: '2', unit: 'l', count: 5 }).error).toBe(
      '5 porções de 2 L passam do rendimento de 9,5 L.',
    )
    expect(portioningSummary('60.000', 'kg', { kind: 'portions', quantity: '1', unit: 'kg', count: 50 }).error).toBe(
      'No máximo 50 etiquetas por produção.',
    )
  })
})

describe('predictedExpiry (Production 10, cases 5 and 6)', () => {
  const now = new Date('2026-11-04T13:40:00Z')

  it('is now plus the period of the mode without a semi-prepared lot', () => {
    const result = predictedExpiry(now, 72, [])
    expect(result.expiresAt.toISOString()).toBe('2026-11-07T13:40:00.000Z')
    expect(result.limitedBy).toBeNull()
  })

  it('is the earliest planned lot when it comes first', () => {
    const lot = { id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e87', code: 'OP-2026-087', item_name: 'Fundo de Legumes', expires_at: '2026-11-04T23:00:00Z' }
    const result = predictedExpiry(now, 72, [lot, { ...lot, code: 'OP-2026-090', expires_at: '2026-11-06T10:00:00Z' }])
    expect(result.expiresAt.toISOString()).toBe('2026-11-04T23:00:00.000Z')
    expect(result.limitedBy?.code).toBe('OP-2026-087')
    expect(result.byRecipe.toISOString()).toBe('2026-11-07T13:40:00.000Z')
  })
})

