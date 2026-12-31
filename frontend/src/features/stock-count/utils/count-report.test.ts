import { describe, expect, it } from 'vitest'

import { COUNT_REPORT_ITEMS, REPORT, reportItem, resultItem, validatedCount } from '../test-support/fixtures'
import { accuracyChange, barShare, consumptionSummary, differencePlaces, differencesWithoutCost, previousCounts, topDifferences } from './count-report'

describe('topDifferences', () => {
  it('ranks ten of each side by the value, without the items of no value', () => {
    // Case 01
    const many = Array.from({ length: 12 }, (_, n) => resultItem({ id: String(n), estimated_value: `-${n + 1}.00` }))
    expect(topDifferences(many, 'shortage').map((item) => item.estimated_value)).toEqual(['-12.00', '-11.00', '-10.00', '-9.00', '-8.00', '-7.00', '-6.00', '-5.00', '-4.00', '-3.00'])
    expect(topDifferences(COUNT_REPORT_ITEMS, 'surplus').map((item) => item.item.name)).toEqual(['Refrigerante Cola Lata 350 ml', 'Peito de frango'])
    expect(topDifferences([resultItem({ estimated_value: '0.00' })], 'shortage')).toEqual([])
    expect(differencesWithoutCost(COUNT_REPORT_ITEMS)).toBe(1)
  })
})

describe('differencePlaces', () => {
  it('counts an item in each of its groups, and once in the count', () => {
    // Case 02
    const places = differencePlaces(COUNT_REPORT_ITEMS)
    expect(places.groups.map(({ name, items, withDifference, recounted, shortage, surplus }) => [name, items, withDifference, recounted, shortage, surplus])).toEqual([
      ['Bebidas do Salão', 4, 3, 0, '214.40', '38.00'],
      ['Carnes e Aves', 3, 3, 2, '182.00', '21.60'],
      ['Insumos Secos e Grãos', 4, 2, 0, '32.00', '0.00'],
    ])
    expect(places).toMatchObject({ inManyGroups: 1, recounted: 2, items: 10 })
    // The categories do not overlap: they add up to the shortages of the summary
    expect(places.categories.reduce((sum, row) => sum + Number(row.shortage), 0)).toBeCloseTo(396.4)
  })

  it('has no groups for a count without them, and "Sem grupo" for an item left out', () => {
    // Case 02
    expect(differencePlaces([resultItem({ groups: [] })]).groups).toEqual([])
    expect(differencePlaces([resultItem(), resultItem({ groups: [] })]).groups.map((row) => row.name).sort()).toEqual(['Bebidas do Salão', 'Sem grupo'])
  })
})

describe('consumptionSummary', () => {
  it('compares only what the productions explain, and says what it left out', () => {
    // Case 03
    const semi = REPORT.items[4]!
    const summary = consumptionSummary([
      semi,
      reportItem({ judged: false, unexplained_value: null }),
      reportItem({ estimated: '0' }),
      reportItem({ cost_missing: true, losses_value: '0.00' }),
      reportItem({ real: '0', estimated: '0', losses: '0', losses_value: '0.00' }),
    ])
    expect(summary.compared.map((item) => item.item.name)).toEqual([semi.item.name])
    expect(summary).toMatchObject({ direct: 1, withoutEstimate: 1, withoutCost: 1, lossesTotal: '60.00' })
    expect(summary.losses).toHaveLength(2)
  })
})

describe('previousCounts', () => {
  const current = validatedCount(20, '80')

  it('keeps the seven latest validated counts of the same kind before this one, oldest first', () => {
    // Case 04
    const counts = [
      current,
      validatedCount(25, '99'),
      validatedCount(19, '70', { reversed_at: '2026-11-20T10:00:00Z' }),
      validatedCount(18, '70', { completeness: 'partial' }),
      validatedCount(17, null),
      ...Array.from({ length: 9 }, (_, n) => validatedCount(n + 1, '70')),
    ]
    expect(previousCounts(current, counts).map((count) => count.code)).toEqual(['CT-0003', 'CT-0004', 'CT-0005', 'CT-0006', 'CT-0007', 'CT-0008', 'CT-0009'])
  })

  it('reads a count without completeness as partial, and one without cut by its submission', () => {
    // Case 04
    const old = validatedCount(3, '70', { completeness: null, cut_at: null })
    expect(previousCounts(current, [old])).toEqual([])
    expect(previousCounts({ ...current, completeness: 'partial' }, [old])).toHaveLength(1)
  })
})

describe('accuracyChange', () => {
  it.each([
    ['30.00', '26.5', '3,5 pontos acima da anterior'],
    ['89.00', '90.00', '1 ponto abaixo da anterior'],
    ['90.00', '90.00', 'igual à anterior'],
  ])('compares %s with %s', (now, before, text) => {
    // Case 05
    expect(accuracyChange(now, before)).toBe(text)
  })
})

describe('barShare', () => {
  it('stays between 0 and 1, also without a scale or below zero', () => {
    expect(barShare('5', 10)).toBe(0.5)
    expect(barShare('-5', 10)).toBe(0)
    expect(barShare('0', 0)).toBe(0)
  })
})
