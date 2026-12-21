import { describe, expect, it } from 'vitest'

import { linkSupplierFormSchema, supplierPriceFormSchema } from './item-supplier-form.schema'
import { itemSupplierSchema } from './item-supplier.schema'

const ROW = {
  price: '24.5000',
  price_updated_at: '2026-12-12T13:00:00Z',
  price_source: 'entry',
  supplier: { id: '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b', name: 'Hortifrúti São José', is_active: true },
  primary_vendor_name: 'Rafael Souza',
  unit: 'kg',
  linked_at: '2026-12-01T10:00:00Z',
}

describe('itemSupplierSchema', () => {
  it('1: accepts a row with price, origin and vendor', () => {
    expect(itemSupplierSchema.safeParse(ROW).success).toBe(true)
  })

  it('2: accepts a row without price and without vendor', () => {
    const row = { ...ROW, price: null, price_updated_at: null, price_source: null, primary_vendor_name: null }
    expect(itemSupplierSchema.safeParse(row).success).toBe(true)
  })

  it('3: reads an unknown price source as text', () => {
    expect(itemSupplierSchema.safeParse({ ...ROW, price_source: 'import' }).success).toBe(true)
  })

  it('rejects a supplier id that is not a UUID', () => {
    expect(itemSupplierSchema.safeParse({ ...ROW, supplier: { ...ROW.supplier, id: 'x' } }).success).toBe(false)
  })
})

describe('supplierPriceFormSchema', () => {
  const message = (price: string | null) => {
    const result = supplierPriceFormSchema.safeParse({ price })
    return result.success ? null : result.error.issues[0]?.message
  }

  it('4: accepts null and a positive price; rejects zero, negative and above the ceiling', () => {
    expect(message(null)).toBeNull()
    expect(message('24.5')).toBeNull()
    expect(message('0')).toBe('Informe um preço maior que zero.')
    expect(message('-1')).toBe('Informe um preço maior que zero.')
    expect(message('100000')).toBe('O preço pode ir até R$ 99.999,9999.')
  })

  it('requires the supplier to link', () => {
    expect(linkSupplierFormSchema.safeParse({ supplierId: '', price: null }).success).toBe(false)
    expect(linkSupplierFormSchema.safeParse({ supplierId: ROW.supplier.id, price: null }).success).toBe(true)
  })
})
