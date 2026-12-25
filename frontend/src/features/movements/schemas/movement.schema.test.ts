import { describe, expect, it } from 'vitest'

import { COMPENSATION, COST_ADJUSTMENT, movement, movementItem, PRODUCTION_OUTPUT, PURCHASE_ENTRY, reversalPreview, SALE_CONSUMPTION, UNIT_CHANGE } from '../fixtures'
import { movementItemSchema, movementSchema, movementsSummarySchema, reversalPreviewSchema } from './movement.schema'

describe('reversalPreviewSchema', () => {
  it('reads a preview, with or without a cost, and refuses an incomplete one', () => {
    // Transactions 26 · case 1
    expect(reversalPreviewSchema.safeParse(reversalPreview()).success).toBe(true)
    expect(reversalPreviewSchema.safeParse(reversalPreview({ average_cost_after: null })).success).toBe(true)
    const { cost_adjusted: _, ...incomplete } = reversalPreview()
    expect(reversalPreviewSchema.safeParse(incomplete).success).toBe(false)
  })
})

describe('movementSchema', () => {
  it('reads the reversal a compensation closes', () => {
    // Transactions 26 · case 1
    expect(movementSchema.parse(COMPENSATION).compensates).toEqual(COMPENSATION.compensates)
  })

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

  it('accepts a cost adjustment', () => {
    // Transactions 24 · case 1
    expect(movementSchema.parse(UNIT_CHANGE).movement_type).toBe('unit_change') // Inventory 64 · case 18
    expect(movementSchema.parse(COST_ADJUSTMENT)).toMatchObject({ movement_type: 'cost_adjustment', quantity: '0.000' })
  })

  it('accepts a line of a production order and a manual line without origin', () => {
    // Transactions 12 · case 01
    expect(movementSchema.parse(PRODUCTION_OUTPUT).reference).toEqual({ id: PRODUCTION_OUTPUT.reference!.id, code: 'OP-2026-084' })
    expect(movementSchema.parse(movement())).toMatchObject({ origin: null, reference: null })
  })

  it('accepts a consumption of a sale posting', () => {
    // Transactions 17 · case 01
    const parsed = movementSchema.parse(SALE_CONSUMPTION)

    expect(parsed).toMatchObject({ movement_type: 'sale_consumption', origin: 'sales' })
    expect(parsed.reference?.code).toBe('VD-2026-001')
  })

  it('accepts an Entrada written by a purchase', () => {
    // Transactions 22 · case 01
    const parsed = movementSchema.parse(PURCHASE_ENTRY)

    expect(parsed).toMatchObject({ movement_type: 'purchase', origin: 'purchasing', is_reversible: false })
    expect(parsed.reference?.code).toBe('CP-0042')
  })

  it('refuses an unknown origin and an unknown type', () => {
    // Transactions 17 · case 02
    expect(movementSchema.safeParse({ ...SALE_CONSUMPTION, origin: 'kitchen' }).success).toBe(false)
    expect(movementSchema.safeParse({ ...SALE_CONSUMPTION, movement_type: 'sale_return' }).success).toBe(false)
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

describe('movementItemSchema', () => {
  it('reads an item without the reservation fields', () => {
    // Stock-Count 22 · case 6
    const parsed = movementItemSchema.parse({ ...movementItem(), reserved_quantity: '1.000', free_quantity: '2.000', reservations: [] })

    expect(parsed.stock).toBe('45.500')
    expect(parsed).not.toHaveProperty('reserved_quantity')
    expect(parsed).not.toHaveProperty('free_quantity')
    expect(parsed).not.toHaveProperty('reservations')
  })
})
