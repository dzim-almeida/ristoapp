import { describe, expect, it } from 'vitest'

import { ADJUSTED_CYCLE_DETAIL, CMV_CYCLES, CMV_EMPTY, CYCLE_DETAIL, CYCLES, SOLD_CYCLE } from '../test-support/fixtures'
import { cmvCyclesSchema, cycleDetailSchema, cycleRevisionSchema } from './cmv.schema'

describe('cmvCyclesSchema', () => {
  it('accepts the closed cycles, the incomplete ones and a period without a cycle (the shape of GET /stock-count/cmv)', () => {
    // Stock-Count 32 · case 09 to 11
    for (const period of [CMV_CYCLES, CMV_EMPTY]) expect(cmvCyclesSchema.parse(period)).toEqual(period)
    expect(cmvCyclesSchema.safeParse({ ...CMV_CYCLES, cycles: [{ ...CYCLES[0]!, total: 'abc' }] }).success).toBe(false)
    // The old shape of the period (seal and days) is no longer the contract
    expect(cmvCyclesSchema.safeParse({ start: '2026-11-23', end: '2026-11-29', seal: 'exact', total: '763.70', days: [] }).success).toBe(false)
  })

  it('knows the three kinds of revision and refuses another one', () => {
    // Stock-Count 32 · case 09
    const base = { at: '2026-12-06T13:00:00Z', reason: null, item: null, movement_type: null, value: null }
    for (const kind of ['reversal', 'closing_reversed', 'changed_since_validation']) expect(cycleRevisionSchema.safeParse({ ...base, kind }).success).toBe(true)
    expect(cycleRevisionSchema.safeParse({ ...base, kind: 'other' }).success).toBe(false)
  })
})

describe('cost adjustment of the cycle (Stock-Count 43)', () => {
  it('1: needs cost_adjustments_value in the cycle and in each item', () => {
    expect(cycleDetailSchema.parse(ADJUSTED_CYCLE_DETAIL)).toEqual(ADJUSTED_CYCLE_DETAIL)
    const { cost_adjustments_value: _cycle, ...withoutCycle } = ADJUSTED_CYCLE_DETAIL
    expect(cycleDetailSchema.safeParse(withoutCycle).success).toBe(false)
    const { cost_adjustments_value: _item, ...item } = ADJUSTED_CYCLE_DETAIL.items[0]!
    expect(cycleDetailSchema.safeParse({ ...ADJUSTED_CYCLE_DETAIL, items: [item] }).success).toBe(false)
  })
})

describe('cycleDetailSchema', () => {
  it('accepts the cycle with its items, one of them with a surplus', () => {
    // Stock-Count 32 · case 12
    expect(cycleDetailSchema.parse(CYCLE_DETAIL)).toEqual(CYCLE_DETAIL)
    expect(CYCLE_DETAIL.items.some((item) => item.negative)).toBe(true)
  })
})

describe('the sales of the cycle (Stock-Count 61 · case 06)', () => {
  it('reads as null what an older API does not send', () => {
    const { sales: _sales, ...cycle } = SOLD_CYCLE
    const { sales: _expected, ...composition } = cycle.composition
    const period = { start: CMV_CYCLES.start, end: CMV_CYCLES.end, total: CMV_CYCLES.total, cycles: [{ ...cycle, composition }], incomplete: [] }
    const parsed = cmvCyclesSchema.parse(period)
    expect(parsed.sales).toBeNull()
    expect(parsed.cycles[0]!.sales).toBeNull()
    expect(parsed.cycles[0]!.composition.sales).toBeNull()
  })

  it('keeps a reason it does not know and the totals of the period', () => {
    const sales = { cycles_used: 1, cmv: '775.70', revenue: '2800.00', cmv_percent: '27.70', covered_percent: '92.0' }
    const parsed = cmvCyclesSchema.parse({ ...CMV_CYCLES, cycles: [{ ...SOLD_CYCLE, sales: { ...SOLD_CYCLE.sales, reasons: ['future_reason'] } }], sales })
    expect(parsed.cycles[0]!.sales!.reasons).toEqual(['future_reason'])
    expect(parsed.sales).toEqual(sales)
  })
})

describe('the postings to be confirmed (Stock-Count 64 · case 04)', () => {
  it('reads an empty list when an older API does not send them', () => {
    const { postings_incomplete_value: _postings, ...sales } = SOLD_CYCLE.sales!
    const parsed = cmvCyclesSchema.parse({ ...CMV_CYCLES, cycles: [{ ...SOLD_CYCLE, sales }] })
    expect(parsed.cycles[0]!.sales!.postings_incomplete_value).toEqual([])
  })
})
