import { describe, expect, it } from 'vitest'

import type { Item, ItemFormValues } from '../types'
import { toBaseUnitChangePayload } from './base-unit-change.schema'
import { itemEditValues, toUpdateItemPayload } from './item-edit.schema'
import { itemFormDefaults } from './item-form.schema'
import { historyEntrySchema, itemSchema } from './item.schema'
import { packageFormSchema } from './package-form.schema'

const ITEM: Item = {
  id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
  name: 'Milho em conserva',
  sku: null,
  description: null,
  category: { id: 'd23fab43-c70f-473b-ac39-629e6694bb38', name: 'Secos', is_active: true },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'kg',
  base_unit: 'g',
  min_stock: '5.000',
  max_stock: '30.000',
  stock: '12.000',
  stock_level: 'ideal',
  average_cost: '10.7500',
  last_purchase_cost: '10.7500',
  stock_value: '129.00',
  is_active: true,
  is_newly_created: true,
  last_counted_at: null,
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  packages: [],
  created_at: '2026-10-08T17:00:37.762082Z',
  updated_at: '2026-10-08T17:00:37.762082Z',
}

const ENTRY = {
  id: '3682889a-1850-43b0-9bf2-ca753241a88d',
  entity_type: 'item',
  entity_id: ITEM.id,
  entity_name: 'Milho em conserva',
  action: 'create',
  changes: null,
  actor_name: 'Rafael Souza',
  created_at: '2026-10-08T17:00:37.762082Z',
}

describe('item detail schemas', () => {
  it('requires is_newly_created in the item', () => {
    // case 01
    expect(itemSchema.safeParse(ITEM).success).toBe(true)
    const { is_newly_created: _removed, ...without } = ITEM
    expect(itemSchema.safeParse(without).success).toBe(false)
  })

  it('reads history entries with and without changes', () => {
    // case 02
    expect(historyEntrySchema.safeParse(ENTRY).success).toBe(true)
    const update = { ...ENTRY, action: 'update', changes: { name: { from: 'Milho', to: 'Milho em conserva' } } }
    expect(historyEntrySchema.safeParse(update).success).toBe(true)
  })

  it('sends only what changed', () => {
    // case 03
    const values = itemEditValues(ITEM)
    expect(toUpdateItemPayload(ITEM, values)).toEqual({})
    expect(toUpdateItemPayload(ITEM, { ...values, name: ' Milho verde ' })).toEqual({ name: 'Milho verde' })
    expect(toUpdateItemPayload(ITEM, { ...values, minStock: '4' })).toEqual({ min_stock: '4', max_stock: '30.000' })
    expect(toUpdateItemPayload(ITEM, { ...values, unit: 'g', minStock: '5000.000', maxStock: '30000.000' })).toEqual({
      unit: 'g',
      min_stock: '5000.000',
      max_stock: '30000.000',
    })
  })

  it('sends the correction factor only when it changed', () => {
    // Inventory 13 §6.2
    const values = itemEditValues(ITEM)
    expect(values.correctionFactor).toBe('1.00')
    expect(toUpdateItemPayload(ITEM, { ...values, correctionFactor: '1.0' })).toEqual({})
    expect(toUpdateItemPayload(ITEM, { ...values, correctionFactor: '1.15' })).toEqual({ correction_factor: '1.15' })
  })

  it('sends is_resale only when it changed, never for a semi-prepared item', () => {
    // Inventory 25 · case 03
    const values = itemEditValues(ITEM)
    expect(values.isResale).toBe(false)
    expect(toUpdateItemPayload(ITEM, values)).toEqual({})
    expect(toUpdateItemPayload(ITEM, { ...values, isResale: true })).toEqual({ is_resale: true })
    const semi = { ...ITEM, kind: 'semi_prepared' as const }
    expect(toUpdateItemPayload(semi, { ...itemEditValues(semi), isResale: true })).toEqual({})
  })

  it('never sends the name of a semi-prepared item', () => {
    // Inventory 13 §6.3
    const semi: Item = { ...ITEM, kind: 'semi_prepared' }
    expect(toUpdateItemPayload(semi, { ...itemEditValues(semi), name: 'Outro nome', sku: 'X1' })).toEqual({ sku: 'X1' })
  })

  it('refuses the name of another package of the item', () => {
    // case 05
    const schema = packageFormSchema({ unit: 'kg', otherNames: ['Lata', 'Caixa'] })
    const result = schema.safeParse({ name: 'lata', factorQuantity: '1.2', factorUnit: 'kg' })
    expect(result.success).toBe(false)
    expect(result.error?.issues).toEqual([
      expect.objectContaining({ message: 'Este insumo já tem uma embalagem com este nome.', path: ['name'] }),
    ])
    expect(schema.safeParse({ name: 'Saco', factorQuantity: '5', factorUnit: 'kg' }).success).toBe(true)
  })

  it('builds the base unit change body of Inventory 04 §4.5', () => {
    // case 06
    const values: ItemFormValues = {
      ...itemFormDefaults(),
      unit: 'un',
      minStock: '10',
      maxStock: '60',
      packages: [{ name: 'Caixa', factorQuantity: '12', factorUnit: 'un' }],
      initialQuantity: '2',
      initialUnit: { kind: 'package', index: 0 },
      costMode: 'total',
      initialCost: '96.00',
    }

    expect(toBaseUnitChangePayload(values)).toEqual({
      unit: 'un',
      min_stock: '10',
      max_stock: '60',
      packages: [{ name: 'Caixa', factor: { quantity: '12', unit: 'un' } }],
      initial_stock: { quantity: '2', package_index: 0 },
      initial_cost: { total_value: '96.00' },
    })
  })
})
