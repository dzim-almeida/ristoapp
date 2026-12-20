import { describe, expect, it } from 'vitest'

import { ARUGULA, priceAnalysis } from '../purchase.fixtures'

import { priceAnalysisSchema } from './price-analysis.schema'

describe('price analysis schema (Purchasing 19 §7)', () => {
  it('accepts a cancelled line with the receipt fields null and the frozen estimate filled', () => {
    // case 11
    const result = priceAnalysisSchema.safeParse(priceAnalysis({ items: [ARUGULA] }))
    expect(result.success).toBe(true)
  })

  it('refuses a line whose status is not received or cancelled', () => {
    // case 12
    const bad = priceAnalysis({ items: [{ ...ARUGULA, status: 'pending' as never }] })
    expect(priceAnalysisSchema.safeParse(bad).success).toBe(false)
  })
})
