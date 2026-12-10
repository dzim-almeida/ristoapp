import { describe, expect, it } from 'vitest'

import { RESULT_ITEMS, RESULT_SUMMARY, resultItem } from '../test-support/fixtures'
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

describe('result schema after Stock-Count 19', () => {
  it('reads what was written, the surplus status and the new summary counts', () => {
    // Stock-Count 19 · case 03
    const item = resultItemSchema.parse(resultItem({ written_quantity: '2.300', written_value: '41.40', surplus_status: 'accepted' }))
    expect(item).toMatchObject({ written_quantity: '2.300', written_value: '41.40', surplus_status: 'accepted' })
    expect(resultItemSchema.safeParse(resultItem({ surplus_status: 'ignored' as never })).success).toBe(false)
    const { written_value: _v, surplus_status: _s, estimated_value: _e, cost_missing: _c, ...read } = resultItem()
    expect(resultItemSchema.parse(read).written_quantity).toBeNull()

    expect(resultSummarySchema.parse(RESULT_SUMMARY)).toMatchObject({ labels_missing: 3, items_without_difference: 11 })
  })
})
