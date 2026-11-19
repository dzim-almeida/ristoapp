import { describe, expect, it } from 'vitest'

import { NEVER_POSTED_STATUS, POSTINGS, SUMMARY, posting, salesStatus } from '../fixtures'
import { postingListSchema, postingsSummarySchema, salesStatusSchema, settingsSchema } from './posting.schema'

describe('sales response schemas', () => {
  it('accepts the fixtures as the API answers them', () => {
    // Sales 10 · case 01
    for (const entry of POSTINGS) expect(postingListSchema.safeParse(entry).success).toBe(true)
    expect(postingsSummarySchema.parse(SUMMARY).consumption_value).toBe('18432.50')
    expect(salesStatusSchema.parse(salesStatus()).days_behind).toBe(9)
    expect(salesStatusSchema.parse(NEVER_POSTED_STATUS).posted_until).toBeNull()
    expect(settingsSchema.parse({ rhythm: 'monthly' }).rhythm).toBe('monthly')
  })

  it('refuses a response missing a field', () => {
    // Sales 10 · case 01
    const { items_with_shortfall: _gone, ...entry } = posting()
    const { open_shortfall_items: _items, ...summary } = SUMMARY

    expect(postingListSchema.safeParse(entry).success).toBe(false)
    expect(postingsSummarySchema.safeParse(summary).success).toBe(false)
    expect(salesStatusSchema.safeParse({ ...salesStatus(), overdue: undefined }).success).toBe(false)
    expect(settingsSchema.safeParse({ rhythm: 'yearly' }).success).toBe(false)
  })
})
