import { describe, expect, it } from 'vitest'

import { convertDisplayQuantity, countedAgo, formatQuantity, formatUnitCost } from './utils'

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

  it('says nothing was counted yet', () => {
    // Inventory 32 case 6
    expect(countedAgo(null)).toEqual({ text: 'ainda não contado', tone: 'muted' })
  })

  it('counts local calendar days, with the tone of each band', () => {
    // Inventory 32 case 7
    const now = new Date(2026, 11, 20, 10)
    const ago = (days: number) => countedAgo(new Date(2026, 11, 20 - days, 9).toISOString(), now)
    expect(ago(0)).toEqual({ text: 'contado hoje', tone: 'muted' })
    expect(ago(1)).toEqual({ text: 'contado ontem', tone: 'muted' })
    expect(ago(7)).toEqual({ text: 'contado há 7 dias', tone: 'muted' })
    expect(ago(8)).toEqual({ text: 'contado há 8 dias', tone: 'warning' })
    expect(ago(14)).toEqual({ text: 'contado há 14 dias', tone: 'warning' })
    expect(ago(15)).toEqual({ text: 'contado há 15 dias', tone: 'danger' })
  })

  it('counts 23:50 of the day before as yesterday', () => {
    // Inventory 32 case 8
    const now = new Date(2026, 11, 20, 0, 5)
    expect(countedAgo(new Date(2026, 11, 19, 23, 50).toISOString(), now).text).toBe('contado ontem')
  })
})
