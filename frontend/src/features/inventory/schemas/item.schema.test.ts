import { describe, expect, it } from 'vitest'

import { itemListSchema, itemSchema } from './item.schema'

const ITEM = {
  id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
  name: 'Tomate Italiano',
  sku: null,
  description: null,
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Hortifrúti', is_active: true },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'kg',
  base_unit: 'g',
  min_stock: '10.000',
  max_stock: '80.000',
  stock: '50.000',
  stock_level: 'ideal',
  average_cost: '8.0000',
  last_purchase_cost: null,
  stock_value: '400.00',
  is_active: true,
  is_newly_created: false,
  last_counted_at: null,
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  packages: [],
  created_at: '2026-10-08T17:00:37.762082Z',
  updated_at: '2026-10-08T17:00:37.762082Z',
}

describe('itemSchema', () => {
  it('reads last_counted_at, null or a date, and drops the reservation fields', () => {
    // Inventory 32 · case 15
    expect(itemSchema.parse(ITEM).last_counted_at).toBeNull()
    const counted = { ...ITEM, last_counted_at: '2026-12-01T13:00:00Z', reserved_quantity: '48.000', reservations: [] }
    const parsed = itemSchema.parse(counted)
    expect(parsed.last_counted_at).toBe('2026-12-01T13:00:00Z')
    expect(parsed).not.toHaveProperty('reserved_quantity')
    expect(parsed).not.toHaveProperty('reservations')

    const row = itemListSchema.parse({ ...ITEM, last_counted_at: '2026-12-01T13:00:00-03:00', free_quantity: '2.000' })
    expect(row.last_counted_at).toBe('2026-12-01T13:00:00-03:00')
    expect(row).not.toHaveProperty('free_quantity')
    expect(itemListSchema.safeParse({ ...ITEM, last_counted_at: undefined }).success).toBe(false)
  })

  it('requires is_resale, true or false', () => {
    // Inventory 25 · case 01
    const { is_resale: _resale, ...without } = ITEM

    expect(itemSchema.safeParse(without).success).toBe(false)
    expect(itemSchema.parse({ ...ITEM, is_resale: true }).is_resale).toBe(true)
    expect(itemSchema.parse(ITEM).is_resale).toBe(false)
  })
})
