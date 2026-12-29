// Fictitious suppliers of an item, for the tests of Inventory 56 (never imported by production code)
import type { Item, ItemSupplier } from '../types'

export const SUPPLIER_A = '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b'
export const SUPPLIER_B = '7a2d1c63-2d3e-4f40-9b5c-6d7e8f9a0b1c'

export function itemSupplier(overrides: Partial<ItemSupplier> = {}): ItemSupplier {
  return {
    price: '24.5000',
    price_updated_at: '2026-12-12T15:00:00Z',
    price_source: 'entry',
    supplier: { id: SUPPLIER_A, name: 'Hortifrúti São José', is_active: true },
    primary_vendor_name: 'Rafael Souza',
    unit: 'kg',
    linked_at: '2026-12-01T10:00:00Z',
    ...overrides,
  }
}

export const INACTIVE_SUPPLIER = itemSupplier({
  price: null,
  price_updated_at: null,
  price_source: null,
  primary_vendor_name: null,
  supplier: { id: SUPPLIER_B, name: 'Laticínios Boa Vista', is_active: false },
})

export function supplierItem(overrides: Partial<Item> = {}): Item {
  return { id: '65fe7946-bb26-4a36-9c59-322acdeb072b', name: 'Milho em conserva', unit: 'kg', kind: 'raw', is_active: true, ...overrides } as Item
}
