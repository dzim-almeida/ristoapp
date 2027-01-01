import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { NOVEMBER_PURCHASES } from '../test-support/fixtures'
import { type Comparison, comparedWith, priceChange, priceDifference, pricesDescription, wentUp } from './prices'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
})
afterEach(() => {
  vi.useRealTimers()
})

const NOTHING: Comparison = { kind: 'previous_period', cycles: 0, first_month: null, last_month: null, year: null, before_day: null }
const MEAT = NOVEMBER_PURCHASES.prices!.rows[0]!

describe('pricesDescription', () => {
  it.each<[Partial<Comparison>, string]>([
    // case 01
    [{ first_month: '2026-10', last_month: '2026-10' }, 'Comparado com outubro, maior diferença primeiro'],
    [{ first_month: '2025-12', last_month: '2025-12' }, 'Comparado com dezembro de 2025, maior diferença primeiro'],
    [{ first_month: '2026-06', last_month: '2026-08' }, 'Comparado com junho a agosto, maior diferença primeiro'],
    [{ first_month: '2025-10', last_month: '2025-12' }, 'Comparado com outubro a dezembro de 2025, maior diferença primeiro'],
    [{ first_month: '2025-12', last_month: '2026-02' }, 'Comparado com dezembro de 2025 a fevereiro, maior diferença primeiro'],
    [{ year: 2025 }, 'Comparado com 2025, maior diferença primeiro'],
    [{ cycles: 1 }, 'Comparado com o ciclo anterior, maior diferença primeiro'],
    [{ cycles: 3 }, 'Comparado com os 3 ciclos anteriores, maior diferença primeiro'],
    [{ kind: 'last_cycle' }, 'Comparado com o último ciclo, maior diferença primeiro'],
    [{ kind: 'last_purchase', before_day: '2026-12-03' }, 'Comparado com a última compra antes de 03/12'],
    [{ kind: 'previous_purchase' }, 'Comparado com a compra anterior'],
  ])('says what "before" is (%o)', (comparison, text) => {
    expect(pricesDescription({ ...NOTHING, ...comparison })).toBe(text)
  })

  it('has a form without the order, for the page of all the prices', () => {
    expect(comparedWith({ ...NOTHING, cycles: 1 })).toBe('Comparado com o ciclo anterior')
  })
})

describe('a price that changed', () => {
  it('went up', () => {
    // case 02
    expect(wentUp(MEAT)).toBe(true)
    expect(priceDifference(MEAT)).toBe('R$ 420,00 a mais')
    expect(priceChange(MEAT)).toBe('R$ 62,00 → R$ 67,00 por kg')
  })

  it('went down', () => {
    const row = { ...MEAT, unit: 'l' as const, previous_price: '52.0000', price: '47.0000', change_percent: '-9.6', difference: '-1210.00' }

    expect(wentUp(row)).toBe(false)
    expect(priceDifference(row)).toBe('R$ 1.210,00 a menos')
    expect(priceChange(row)).toBe('R$ 52,00 → R$ 47,00 por L')
  })

  it('says when the last purchase was, if it is not of the period before', () => {
    expect(priceChange({ ...MEAT, previous_date: '2026-09-12' })).toBe('Última compra em 12/09 · R$ 62,00 → R$ 67,00 por kg')
  })

  it('shows four places when two would show the same price', () => {
    // case 03
    expect(priceChange({ ...MEAT, unit: 'g', previous_price: '0.0312', price: '0.0318' })).toBe('R$ 0,0312 → R$ 0,0318 por g')
  })
})
