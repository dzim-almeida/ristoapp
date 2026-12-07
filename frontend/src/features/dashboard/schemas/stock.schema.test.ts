import { describe, expect, it } from 'vitest'

import { STOCK_EMPTY, STOCK_READY } from '../fixtures'

import { stockSchema } from './stock.schema'

describe('stockSchema', () => {
  it('accepts the answer with and without a complete count', () => {
    // Dashboard 09 §10, case 1
    expect(stockSchema.parse(STOCK_READY)).toEqual(STOCK_READY)
    expect(stockSchema.parse(STOCK_EMPTY)).toEqual(STOCK_EMPTY)
  })

  it('keeps the share as text, as the API sends it', () => {
    const bad = { ...STOCK_READY, value: { ...STOCK_READY.value, categories: [{ ...STOCK_READY.value.categories[0], share_percent: 'muito' }] } }

    expect(stockSchema.parse(bad).value.categories[0].share_percent).toBe('muito')
  })
})
