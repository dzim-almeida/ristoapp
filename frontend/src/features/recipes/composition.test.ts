import { describe, expect, it } from 'vitest'

import { allowedUnits, divideDecimal, onFactor, onGross, onNet } from './composition'
import type { CompositionLineValues } from './types'

function line(overrides: Partial<CompositionLineValues> = {}): CompositionLineValues {
  return {
    itemId: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
    itemName: 'Cogumelos',
    itemUnit: 'kg',
    kind: 'raw',
    stockLevel: 'ideal',
    isActive: true,
    unit: 'kg',
    gross: null,
    net: null,
    factor: '1.00',
    lastEdited: 'factor',
    ...overrides,
  }
}

describe('composition', () => {
  it('derives the factor from gross and net', () => {
    // case 01
    expect(onNet(line({ gross: '0.080' }), '0.070').factor).toBe('1.14')
  })

  it('derives the net from gross and factor', () => {
    // case 02
    expect(onFactor(line({ gross: '2.000' }), '1.05').net).toBe('1.905')
    expect(onGross(line({ factor: '1.05' }), '2.000').net).toBe('1.905')
  })

  it('keeps the net typed last when the gross changes', () => {
    // case 03
    const next = onGross(line({ gross: '0.080', net: '0.070', factor: '1.14', lastEdited: 'net' }), '0.140')

    expect(next.net).toBe('0.070')
    expect(next.factor).toBe('2.00')
  })

  it('offers the units of the quantity of the item', () => {
    // case 04
    expect(allowedUnits('ml')).toEqual(['l', 'ml'])
    expect(allowedUnits('un')).toEqual(['un'])
  })

  it('divides exactly, rounding half up', () => {
    expect(divideDecimal('1', '3', 3)).toBe('0.333')
    expect(divideDecimal('2', '3', 2)).toBe('0.67')
    expect(divideDecimal('0.120', '0.120', 2)).toBe('1.00')
    expect(divideDecimal('1', '0', 2)).toBeNull()
  })
})
