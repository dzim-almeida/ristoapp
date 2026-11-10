import { describe, expect, it } from 'vitest'

import { convertDisplayQuantity, formatQuantity, formatUnitCost } from './utils'

describe('inventory utils', () => {
  it('formats quantities in the display unit', () => {
    // case 10
    expect(formatQuantity('45.500', 'kg')).toBe('45,5 kg')
    expect(formatQuantity('12000.000', 'g')).toBe('12.000 g')
    expect(formatQuantity('24.000', 'un')).toBe('24 un')
    expect(formatQuantity('1.500', 'l')).toBe('1,5 L')
  })

  it('formats the unit cost with 2 places, per kg or L for the small units', () => {
    // case 11, changed by Inventory 21 · cases 4 to 6
    expect(formatUnitCost('10.7500', 'kg')).toBe('R$ 10,75 / kg')
    expect(formatUnitCost('12.3456', 'l')).toBe('R$ 12,35 / L')
    expect(formatUnitCost('0.0108', 'g')).toBe('R$ 10,80 / kg')
    expect(formatUnitCost('0.0123', 'ml')).toBe('R$ 12,30 / L')
    expect(formatUnitCost('1.5', 'un')).toBe('R$ 1,50 / un')
    expect(formatUnitCost(null, 'kg')).toBeNull()
  })

  it('converts the range between units of the same quantity', () => {
    // Inventory 08 case 04
    expect(convertDisplayQuantity('5', 'kg', 'g')).toBe('5000.000')
    expect(convertDisplayQuantity('1500', 'g', 'kg')).toBe('1.500')
    expect(convertDisplayQuantity('1234.567', 'g', 'kg')).toBe('1.235')
  })
})
