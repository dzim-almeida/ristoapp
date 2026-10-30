import { describe, expect, it } from 'vitest'

import {
  COMPLETED,
  COMPLETED_DETAIL,
  COMPLETED_FOR_COOK,
  LOST,
  LOST_DETAIL,
  orderDetail,
  PENDING,
} from '../fixtures'
import { orderListItemSchema, orderSchema } from './order.schema'

describe('orderListItemSchema', () => {
  it('accepts a completed, a pending and a cancelled order with a loss', () => {
    // Production 04 · case 01
    for (const item of [COMPLETED, PENDING, LOST]) expect(orderListItemSchema.parse(item)).toEqual(item)
  })

  it('refuses a decimal as a number', () => {
    expect(orderListItemSchema.safeParse({ ...PENDING, planned_quantity: 15 }).success).toBe(false)
  })
})

describe('orderSchema', () => {
  it('accepts a pending, a completed (admin and cook) and a lost order', () => {
    // Production 06 · case 01
    for (const order of [orderDetail(), COMPLETED_DETAIL, COMPLETED_FOR_COOK, LOST_DETAIL]) {
      expect(orderSchema.parse(order)).toEqual(order)
    }
  })
})
