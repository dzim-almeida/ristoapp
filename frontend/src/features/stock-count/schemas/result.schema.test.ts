import { describe, expect, it } from 'vitest'

import { RESULT_ITEMS, RESULT_SUMMARY } from '../fixtures'
import { resultItemSchema, resultSummarySchema } from './result.schema'

describe('result schema', () => {
  it('reads the answers of the admin and of the stockist, the value fields optional', () => {
    // Stock-Count 11 · case 01
    expect(resultItemSchema.parse(RESULT_ITEMS[0])).toMatchObject({ estimated_value: '-87.50', cost_missing: false })
    const { estimated_value: _value, cost_missing: _cost, ...read } = RESULT_ITEMS[0]!
    expect('estimated_value' in resultItemSchema.parse(read)).toBe(false)

    expect(resultSummarySchema.parse(RESULT_SUMMARY).net_value).toBe('-176.40')
    const { shortage_value: _a, surplus_value: _b, net_value: _c, items_without_cost: _d, ...readSummary } = RESULT_SUMMARY
    expect(resultSummarySchema.parse(readSummary)).toEqual(readSummary)
  })
})
