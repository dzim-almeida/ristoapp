import { describe, expect, it } from 'vitest'

import { NEVER_POSTED_STATUS, POSTINGS, SUMMARY, posting, salesStatus } from '../fixtures'
import { postingListSchema, postingsSummarySchema, salesStatusSchema, settingsSchema } from './posting.schema'

describe('sales response schemas', () => {
  it('accepts the fixtures as the API answers them', () => {
    // Sales 10 · case 01; Sales 21 · case 2 (no shortfall fields)
    for (const entry of POSTINGS) expect(postingListSchema.safeParse(entry).success).toBe(true)
    expect(postingsSummarySchema.parse(SUMMARY).consumption_value).toBe('18432.50')
    expect(salesStatusSchema.parse(salesStatus()).days_behind).toBe(9)
    expect(salesStatusSchema.parse(NEVER_POSTED_STATUS).posted_until).toBeNull()
    expect(settingsSchema.parse({ rhythm: 'monthly' }).rhythm).toBe('monthly')
  })

  it('refuses a response missing a field', () => {
    // Sales 10 · case 01
    const { items_count: _gone, ...entry } = posting()
    const { consumption_value: _value, ...summary } = SUMMARY

    expect(postingListSchema.safeParse(entry).success).toBe(false)
    expect(postingsSummarySchema.safeParse(summary).success).toBe(false)
    expect(salesStatusSchema.safeParse({ ...salesStatus(), overdue: undefined }).success).toBe(false)
    expect(settingsSchema.safeParse({ rhythm: 'yearly' }).success).toBe(false)
  })

  it('takes the list and the cards of Sales 20, with no shortfall fields', () => {
    // Sales 21 · case 2
    expect(postingsSummarySchema.parse({ ...SUMMARY, open_shortfall_items: 7 })).not.toHaveProperty('open_shortfall_items')
    expect(postingListSchema.parse({ ...posting(), items_with_shortfall: 3 })).not.toHaveProperty('items_with_shortfall')
  })
})

describe('the revenue of the list (Sales 32 §6)', () => {
  it('tells an API that does not send it from a posting without value', () => {
    // Sales 32 · case 12
    const { total_revenue: _total, value_pending: _pending, ...old } = posting()
    const parsed = postingListSchema.parse(old)
    expect(parsed.total_revenue).toBeUndefined()
    expect(parsed.value_pending).toBe(false)
    expect(postingListSchema.parse({ ...posting(), total_revenue: null }).total_revenue).toBeNull()
  })
})
