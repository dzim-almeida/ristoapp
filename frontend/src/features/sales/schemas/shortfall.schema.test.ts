import { describe, expect, it } from 'vitest'

import { shortfall, SHORTFALLS_SUMMARY } from '../fixtures'
import { resolutionSchema, shortfallSchema, shortfallsSummarySchema } from './shortfall.schema'

describe('shortfall schemas', () => {
  it('take full answers and MIXED, and refuse a missing field', () => {
    // Sales 15 · case 01
    expect(shortfallSchema.safeParse(shortfall()).success).toBe(true)
    expect(shortfallSchema.safeParse(shortfall({ reason: 'MIXED' })).success).toBe(true)
    expect(shortfallsSummarySchema.safeParse(SHORTFALLS_SUMMARY).success).toBe(true)
    expect(
      resolutionSchema.safeParse({
        item_id: shortfall().item_id,
        name: 'Frango (peito)',
        unit: 'kg',
        resolved: '2.300',
        total_value: '71.76',
        still_pending: '0.000',
        postings: [{ posting_id: shortfall().postings[0]!.posting_id, code: 'VD-2026-007', resolved: '2.300', still_pending: '0.000' }],
      }).success,
    ).toBe(true)
    const { coverable: _coverable, ...missing } = shortfall()
    expect(shortfallSchema.safeParse(missing).success).toBe(false)
  })
})
