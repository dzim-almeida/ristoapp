import { describe, expect, it } from 'vitest'

import { PURCHASES_EMPTY, PURCHASES_READY } from '../fixtures'

import { purchasesPendingSchema } from './purchases-pending.schema'

describe('purchasesPendingSchema', () => {
  it('accepts the ready answer and the empty one', () => {
    // Dashboard 12 §9, case 1
    expect(purchasesPendingSchema.parse(PURCHASES_READY)).toEqual(PURCHASES_READY)
    expect(purchasesPendingSchema.parse(PURCHASES_EMPTY)).toEqual(PURCHASES_EMPTY)
  })
})
