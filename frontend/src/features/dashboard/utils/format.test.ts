import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { dayRange, monthName, monthShort, percent, plural, quantity, shortDate, signedPercent, wholeMoney } from './format'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-12-10T12:00:00Z'))
})
afterEach(() => vi.useRealTimers())

describe('formats of the Painel', () => {
  // Dashboard 07 · case 10
  it.each([
    ['43100.00', 'R$ 43.100'],
    ['-400.00', '−R$ 400'],
    ['0.00', 'R$ 0'],
    ['0.50', 'R$ 1'],
    ['0.49', 'R$ 0'],
    ['-0.40', 'R$ 0'],
    [null, '—'],
  ])('wholeMoney of %s is %s', (value, text) => {
    expect(wholeMoney(value)).toBe(text)
  })

  it.each([
    ['45.7', '45,7%'],
    ['100.0', '100,0%'],
    ['8', '8,0%'],
    ['-8.2', '−8,2%'],
    [null, '—'],
  ])('percent of %s is %s', (value, text) => {
    expect(percent(value)).toBe(text)
  })

  it('signs a change, but not one of zero', () => {
    expect(['8.1', '-4.7', '0.0'].map(signedPercent)).toEqual(['+8,1%', '−4,7%', '0,0%'])
  })

  it('quantity drops the zeros and names the unit', () => {
    expect(quantity('84.000', 'kg')).toBe('84 kg')
    expect(quantity('1250.500', 'l')).toBe('1.250,5 L')
  })

  it('days show the year only when one of them is of another year', () => {
    expect(shortDate('2026-12-03')).toBe('03/12')
    expect(shortDate('2025-12-03')).toBe('03/12/2025')
    expect(dayRange('2026-10-26', '2026-12-03')).toBe('26/10 a 03/12')
    expect(dayRange('2025-12-20', '2026-01-12')).toBe('20/12/2025 a 12/01/2026')
  })

  it('months are written in full or short', () => {
    expect(monthName('2026-11')).toBe('Novembro')
    expect(monthName('2025-11')).toBe('Novembro de 2025')
    expect(monthShort('2026-11')).toBe('Nov')
  })

  it('plural follows the number', () => {
    expect([plural(1, 'ciclo', 'ciclos'), plural(2, 'ciclo', 'ciclos')]).toEqual(['1 ciclo', '2 ciclos'])
  })
})
