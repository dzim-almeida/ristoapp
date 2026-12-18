import { describe, expect, it } from 'vitest'

import type { Supplier, SupplierEditValues } from './types'
import { buildUpdatePayload, cloneEditValues, countChanges, toEditValues } from './utils'

const SUPPLIER: Supplier = {
  id: '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Distribuidora Alvorada',
  description: null,
  is_active: true,
  vendors: [
    { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f60', name: 'Mariana Souza', phone: '11987654321', is_primary: true },
    { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f61', name: 'Renata Faria', phone: '11974560011', is_primary: false },
  ],
  item_count: 4,
  created_at: '2026-09-03T10:00:00.000Z',
  updated_at: '2026-12-15T14:03:11.204Z',
}
const TOKEN = SUPPLIER.updated_at

function edited(change: (values: SupplierEditValues) => void): { base: SupplierEditValues; now: SupplierEditValues } {
  const base = toEditValues(SUPPLIER)
  const now = cloneEditValues(base)
  change(now)
  return { base, now }
}

describe('toEditValues (Purchasing 03 §7)', () => {
  it('turns a null description into an empty text, formats phones and gives each line its own key', () => {
    // case 1
    const values = toEditValues(SUPPLIER)

    expect(values.description).toBe('')
    expect(values.vendors.map((vendor) => vendor.phone)).toEqual(['(11) 98765-4321', '(11) 97456-0011'])
    expect(new Set(values.vendors.map((vendor) => vendor.key)).size).toBe(2)
  })
})

describe('buildUpdatePayload (Purchasing 03 §8.3)', () => {
  it('sends only the token when nothing changed', () => {
    // case 2
    const { base, now } = edited(() => {})

    expect(buildUpdatePayload(base, now, TOKEN)).toEqual({ expected_updated_at: TOKEN })
  })

  it('sends the name and the token when only the name changed', () => {
    // case 3
    const { base, now } = edited((values) => (values.name = ' Alvorada Nova '))

    expect(buildUpdatePayload(base, now, TOKEN)).toEqual({ expected_updated_at: TOKEN, name: 'Alvorada Nova' })
  })

  it('clears the description with null and leaves an equal one out', () => {
    // case 4
    const base = { ...toEditValues(SUPPLIER), description: 'Secos' }
    const cleared = { ...base, description: '  ' }

    expect(buildUpdatePayload(base, cleared, TOKEN).description).toBeNull()
    expect(buildUpdatePayload(base, { ...base }, TOKEN)).not.toHaveProperty('description')
  })

  it('sends the situation when it changed', () => {
    // case 5
    const { base, now } = edited((values) => (values.is_active = false))

    expect(buildUpdatePayload(base, now, TOKEN)).toEqual({ expected_updated_at: TOKEN, is_active: false })
  })

  it('sends the whole vendor list: existing with id, new without, removed absent, digits only', () => {
    // case 6
    const { base, now } = edited((values) => {
      values.vendors[0]!.name = 'Mariana Souza Lima'
      values.vendors.pop() // Renata leaves
      values.vendors.push({ key: 'n1', id: null, name: 'Bruno Dias', phone: '(11) 91234-5678', is_primary: false })
    })

    expect(buildUpdatePayload(base, now, TOKEN).vendors).toEqual([
      { id: SUPPLIER.vendors[0]!.id, name: 'Mariana Souza Lima', phone: '11987654321', is_primary: true },
      { name: 'Bruno Dias', phone: '11912345678', is_primary: false },
    ])
  })

  it('treats swapping the primary as a change of the vendors', () => {
    // case 7
    const { base, now } = edited((values) => {
      values.vendors[0]!.is_primary = false
      values.vendors[1]!.is_primary = true
    })

    expect(buildUpdatePayload(base, now, TOKEN).vendors).toHaveLength(2)
  })

  it('carries the items block only when it has an operation', () => {
    // case 8
    const { base, now } = edited(() => {})
    const empty = { link: [], set_price: [], unlink: [] }
    const block = { link: [{ item_id: 'a', price: '10.0000' }], set_price: [], unlink: [] }

    expect(buildUpdatePayload(base, now, TOKEN, empty)).not.toHaveProperty('items')
    expect(buildUpdatePayload(base, now, TOKEN, block).items).toEqual(block)
  })
})

describe('countChanges', () => {
  it('counts name, description and situation once each', () => {
    // case 9
    const { base, now } = edited((values) => {
      values.name = 'Outro'
      values.description = 'Nova'
      values.is_active = false
    })

    expect(countChanges(base, now)).toBe(3)
  })

  it('counts an added and a removed vendor, adds the item operations and returns to zero when undone', () => {
    // case 9
    const { base, now } = edited((values) => {
      values.vendors.pop()
      values.vendors.push({ key: 'n1', id: null, name: 'Bruno Dias', phone: '(11) 91234-5678', is_primary: false })
    })

    expect(countChanges(base, now)).toBe(2)
    expect(countChanges(base, now, 3)).toBe(5)
    expect(countChanges(base, cloneEditValues(base))).toBe(0)
    const typedAndUndone = cloneEditValues(base)
    typedAndUndone.name = 'Outro'
    typedAndUndone.name = base.name
    expect(countChanges(base, typedAndUndone)).toBe(0)
  })
})
