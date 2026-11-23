import { describe, expect, it } from 'vitest'

import { itemSchema } from './item.schema'

const RESERVATION = (code: string, quantity: string) => ({
  origin: 'production',
  reference_id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c0' + code.slice(-1),
  reference_code: code,
  quantity,
  created_at: '2026-10-29T16:00:00Z',
})

const ITEM = {
  id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
  name: 'Tomate Italiano',
  sku: null,
  description: null,
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Hortifrúti', is_active: true },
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
  reserved_quantity: '48.000',
  free_quantity: '2.000',
  reservations: [RESERVATION('OP-2026-084', '45.000'), RESERVATION('OP-2026-085', '3.000')],
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  packages: [],
  created_at: '2026-10-08T17:00:37.762082Z',
  updated_at: '2026-10-08T17:00:37.762082Z',
}

describe('itemSchema reservations', () => {
  it('accepts an item with two reservations', () => {
    // Inventory 15 · case 01
    const parsed = itemSchema.parse(ITEM)

    expect(parsed.reservations.map((reservation) => [reservation.reference_code, reservation.quantity])).toEqual([
      ['OP-2026-084', '45.000'],
      ['OP-2026-085', '3.000'],
    ])
    expect([parsed.reserved_quantity, parsed.free_quantity]).toEqual(['48.000', '2.000'])
  })

  it('refuses an item without the new fields', () => {
    // Inventory 15 · case 02
    const { reserved_quantity: _reserved, free_quantity: _free, reservations: _list, ...without } = ITEM

    expect(itemSchema.safeParse(without).success).toBe(false)
  })

  it('requires is_resale, true or false', () => {
    // Inventory 25 · case 01
    const { is_resale: _resale, ...without } = ITEM

    expect(itemSchema.safeParse(without).success).toBe(false)
    expect(itemSchema.parse({ ...ITEM, is_resale: true }).is_resale).toBe(true)
    expect(itemSchema.parse(ITEM).is_resale).toBe(false)
  })
})
