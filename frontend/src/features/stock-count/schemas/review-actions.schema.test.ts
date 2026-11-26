import { describe, expect, it } from 'vitest'

import { reviewReasonSchema } from './review-actions.schema'

describe('review reason', () => {
  it('takes 10 to 500 characters', () => {
    // Stock-Count 11 · case 05
    expect(reviewReasonSchema.safeParse('a'.repeat(9)).success).toBe(false)
    expect(reviewReasonSchema.safeParse('a'.repeat(501)).success).toBe(false)
    expect(reviewReasonSchema.safeParse('a'.repeat(10)).success).toBe(true)
    expect(reviewReasonSchema.safeParse('a'.repeat(500)).success).toBe(true)
  })
})
