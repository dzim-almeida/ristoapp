import { describe, expect, it } from 'vitest'

import { myMovement } from '../fixtures'
import { myMovementSchema } from './my-movement.schema'

describe('myMovementSchema (Inventory 34 · cases 4 and 5)', () => {
  it('reads each kind with its null fields, and refuses an unknown kind', () => {
    // Case 4
    const rows = [
      myMovement(),
      myMovement({ kind: 'label_return', use_id: null }),
      myMovement({ kind: 'label_leftover', use_id: null }),
      myMovement({ kind: 'production', lot_code: null, label: null, use_id: null, reference_code: 'OP-2026-091', quantity: '5.000' }),
      myMovement({ kind: 'declared_loss', lot_code: null, label: null, use_id: null, loss_id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000b1', cause: 'dropped', can_edit: true }),
      myMovement({ kind: 'discard', label: null, use_id: null, quantity: '2.500' }),
    ]
    for (const row of rows) expect(myMovementSchema.parse(row).kind).toBe(row.kind)
    expect(myMovementSchema.safeParse({ ...myMovement(), kind: 'sale' }).success).toBe(false)
  })

  it('refuses the quantity as a JSON number', () => {
    // Case 5
    expect(myMovementSchema.safeParse({ ...myMovement(), quantity: 0.5 }).success).toBe(false)
  })
})
