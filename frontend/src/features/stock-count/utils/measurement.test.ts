// Tests of utils/measurement.ts.
import { describe, expect, it } from 'vitest'

import { groupAfter, groupDone, groupStatus, itemBadge, toDisplayTotal } from './measurement'

describe('toDisplayTotal', () => {
  const BOX = { id: '0a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d', name: 'Caixa', factor: '12.0000' }
  const BAG = { id: '5a6b7c8d-9e0f-4a1b-8c2d-3e4f5a6b7c8d', name: 'Saco', factor: '5000.0000' }

  it('adds boxes and units, and bags and grams in kg', () => {
    // Stock-Count 10 · case 03
    expect(
      toDisplayTotal(
        [
          { quantity: '3', unit: null, packageId: BOX.id },
          { quantity: '5', unit: 'un', packageId: null },
        ],
        { unit: 'un', packages: [BOX] },
      ),
    ).toBe('41.000')
    expect(
      toDisplayTotal(
        [
          { quantity: '2', unit: null, packageId: BAG.id },
          { quantity: '500', unit: 'g', packageId: null },
        ],
        { unit: 'kg', packages: [BAG] },
      ),
    ).toBe('10.500')
  })

  it('rounds as the backend: 4 places in the base, half up to 3 in the display unit', () => {
    // Stock-Count 10 · case 04
    const third = { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', name: 'Porção', factor: '0.3333' }
    // 0.333 kg + 0.667 g = 333.6670 g → 0.333667 kg → 0.334
    expect(
      toDisplayTotal(
        [
          { quantity: '0.333', unit: 'kg', packageId: null },
          { quantity: '0.667', unit: 'g', packageId: null },
        ],
        { unit: 'kg', packages: [] },
      ),
    ).toBe('0.334')
    // 3 × 0.3333 g = 0.9999 g → 0.001 kg
    expect(toDisplayTotal([{ quantity: '3', unit: null, packageId: third.id }], { unit: 'kg', packages: [third] })).toBe('0.001')
    expect(toDisplayTotal([{ quantity: null, unit: 'g', packageId: null }], { unit: 'kg', packages: [] })).toBeNull()
  })
})

describe('groupStatus and itemBadge', () => {
  it('reads the group by counted plus excluded against the total', () => {
    // Stock-Count 10 · case 05
    expect(groupStatus({ total: 6, counted: 0, excluded: 0 })).toBe('pending')
    expect(groupStatus({ total: 6, counted: 4, excluded: 1 })).toBe('partial')
    expect(groupStatus({ total: 6, counted: 5, excluded: 1 })).toBe('complete')
  })

  it('reads the item badge', () => {
    expect(itemBadge({ status: 'counted', total: '41.000' })).toBe('counted')
    expect(itemBadge({ status: 'counted', total: '0.000' })).toBe('zero')
    expect(itemBadge({ status: 'pending', total: null })).toBe('pending')
    expect(itemBadge({ status: 'excluded', total: null })).toBe('excluded')
    // F1 (2026-12-04): a semi-prepared item counted by its labels has no total of parts
    expect(itemBadge({ status: 'counted', total: null })).toBe('counted')
  })
})

describe('groupDone and groupAfter (Stock-Count 41)', () => {
  const group = (id: string, position: number) => ({ id, name: id, position, total: 3, counted: 0, excluded: 0 })

  it('is done when every item is counted or excluded, and an empty group has nothing left', () => {
    // case 01
    expect(groupDone({ total: 6, counted: 5, excluded: 1 })).toBe(true)
    expect(groupDone({ total: 6, counted: 4, excluded: 1 })).toBe(false)
    expect(groupDone({ total: 0, counted: 0, excluded: 0 })).toBe(true)
  })

  it('returns the group after the current one, in the order of the position', () => {
    // case 02
    const groups = [group('c', 3), group('a', 1), group('b', 2)]

    expect(groupAfter(groups, 'a')?.id).toBe('b')
    expect(groupAfter(groups, 'b')?.id).toBe('c')
  })

  it('returns null at the last group and for a group that is not in the list', () => {
    // case 03
    const groups = [group('a', 1), group('b', 2)]

    expect(groupAfter(groups, 'b')).toBeNull()
    expect(groupAfter(groups, 'zzz')).toBeNull()
    expect(groupAfter([], 'a')).toBeNull()
  })
})
