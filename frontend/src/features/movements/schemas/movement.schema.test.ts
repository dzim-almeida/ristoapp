import { describe, expect, it } from 'vitest'

import { movement } from '../fixtures'
import { movementSchema, movementsSummarySchema } from './movement.schema'

describe('movementSchema', () => {
  it('accepts the movement of Transactions 02 and a reversal without balance', () => {
    // Transactions 05 · case 05
    expect(movementSchema.safeParse(movement()).success).toBe(true)
    const reversal = movement({
      movement_type: 'reversal',
      balance_after: null,
      reversal_of: { id: '7a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d', code: 'MV-7A1B2C3D' },
      is_reversible: false,
    })
    expect(movementSchema.safeParse(reversal).success).toBe(true)
  })

  it('refuses numbers where the API sends decimal text', () => {
    expect(movementSchema.safeParse({ ...movement(), quantity: 15 }).success).toBe(false)
  })

  it('accepts a negative card', () => {
    expect(
      movementsSummarySchema.safeParse({
        purchases_value: '-1500.00',
        production_use_value: '0.00',
        waste_value: '0.00',
        reversals_count: 1,
      }).success,
    ).toBe(true)
  })
})
