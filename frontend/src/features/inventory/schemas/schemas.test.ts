import { describe, expect, it } from 'vitest'

import { readInventoryQuery, toInventoryQuery } from './filters.schema'
import { itemListSchema, itemsSummarySchema } from './item.schema'

const UUID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'

const ITEM = {
  id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  name: 'Tomate Cereja Orgânico',
  sku: 'PROD-0112',
  category: { id: UUID, name: 'Hortifrúti', is_active: true },
  unit: 'kg',
  valuation_method: 'moving_average',
  stock: '1.500',
  min_stock: '5.000',
  stock_level: 'critical',
  current_cost: '18.2000',
  stock_value: '27.30',
  is_active: true,
}

describe('itemListSchema', () => {
  it('accepts the example of Inventory 03 and null values for the cook', () => {
    // case 01
    expect(itemListSchema.safeParse(ITEM).success).toBe(true)
    expect(itemListSchema.safeParse({ ...ITEM, current_cost: null, stock_value: null }).success).toBe(true)
  })

  it('refuses decimals that are not fixed-point text', () => {
    // case 02
    expect(itemListSchema.safeParse({ ...ITEM, stock: 1.5 }).success).toBe(false)
    expect(itemListSchema.safeParse({ ...ITEM, stock: '1,5' }).success).toBe(false)
  })

  it('refuses unknown levels and units', () => {
    // case 03
    expect(itemListSchema.safeParse({ ...ITEM, stock_level: 'warning' }).success).toBe(false)
    expect(itemListSchema.safeParse({ ...ITEM, unit: 'kg2' }).success).toBe(false)
  })
})

describe('itemsSummarySchema', () => {
  it('accepts a null total value (cook)', () => {
    // case 04
    const summary = { total_stock_value: null, active_items: 482, below_minimum: 12, active_categories: 14 }
    expect(itemsSummarySchema.safeParse(summary).success).toBe(true)
  })
})

describe('inventory filters in the URL', () => {
  it('reads the defaults from an empty query', () => {
    // case 05
    expect(readInventoryQuery({})).toEqual({ search: '', categoryId: null, status: 'all', level: null, page: 1 })
  })

  it('reads every filter, the search trimmed', () => {
    // case 06
    expect(
      readInventoryQuery({ busca: ' tomate ', categoria: UUID, status: 'all', nivel: 'below_minimum', pagina: '3' }),
    ).toEqual({ search: 'tomate', categoryId: UUID, status: 'all', level: 'below_minimum', page: 3 })
  })

  it('falls back field by field and cuts the search at 120', () => {
    // case 07
    const filters = readInventoryQuery({
      categoria: 'abc',
      status: 'deleted',
      nivel: 'warning',
      pagina: '0',
      busca: 'x'.repeat(130),
    })

    expect(filters).toEqual({ search: 'x'.repeat(120), categoryId: null, status: 'all', level: null, page: 1 })
  })

  it('takes the first value of a repeated parameter', () => {
    // case 08
    expect(readInventoryQuery({ nivel: ['low', 'ideal'] }).level).toBe('low')
  })

  it('leaves the defaults out of the URL', () => {
    // case 09
    const defaults = readInventoryQuery({})
    expect(toInventoryQuery(defaults)).toEqual({})
    expect(toInventoryQuery({ ...defaults, status: 'all', page: 1 })).toEqual({})
    expect(toInventoryQuery({ ...defaults, status: 'active' })).toEqual({ status: 'active' })
  })
})
