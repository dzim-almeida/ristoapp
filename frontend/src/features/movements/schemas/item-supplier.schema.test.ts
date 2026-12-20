import { describe, expect, it } from 'vitest'

import { entrySupplierSchema } from './item-supplier.schema'

const ROW = { price: '5.2000', unit: 'kg', supplier: { id: '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b', name: 'Hortifrúti São José', is_active: true } }

describe('entrySupplierSchema', () => {
  it('1: accepts a row with a price, a unit and an active supplier', () => {
    expect(entrySupplierSchema.safeParse(ROW).success).toBe(true)
  })

  it('2: accepts a row without a price and drops the fields it does not read', () => {
    const parsed = entrySupplierSchema.parse({ ...ROW, price: null, price_source: 'import', primary_vendor_name: 'Rafael Souza', linked_at: 'x' })
    expect(parsed).toEqual({ price: null, unit: 'kg', supplier: ROW.supplier })
  })

  it('3: rejects a supplier id that is not a UUID and an unknown unit', () => {
    expect(entrySupplierSchema.safeParse({ ...ROW, supplier: { ...ROW.supplier, id: 'x' } }).success).toBe(false)
    expect(entrySupplierSchema.safeParse({ ...ROW, unit: 'cx' }).success).toBe(false)
  })
})
