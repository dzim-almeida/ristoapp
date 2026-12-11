import { describe, expect, it } from 'vitest'

import { CMV_CYCLES, CMV_EMPTY, CYCLE_DETAIL, CYCLES } from '../test-support/fixtures'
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

describe('cycleDetailSchema', () => {
  it('accepts the cycle with its items, one of them with a surplus', () => {
    // Stock-Count 32 · case 12
    expect(cycleDetailSchema.parse(CYCLE_DETAIL)).toEqual(CYCLE_DETAIL)
    expect(CYCLE_DETAIL.items.some((item) => item.negative)).toBe(true)
  })
})
