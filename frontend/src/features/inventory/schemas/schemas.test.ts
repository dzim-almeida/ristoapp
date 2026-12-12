import { describe, expect, it } from 'vitest'

import { toListParams } from '../service'

import { readInventoryQuery, toInventoryQuery } from './filters.schema'
import { itemListSchema, itemSchema, itemsSummarySchema, recipeByItemSchema } from './item.schema'

const UUID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'

const ITEM = {
  id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  name: 'Tomate Cereja Orgânico',
  sku: 'PROD-0112',
  category: { id: UUID, name: 'Hortifrúti', is_active: true },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'kg',
  stock: '1.500',
  min_stock: '5.000',
  stock_level: 'critical',
  average_cost: '18.2000',
  stock_value: '27.30',
  is_active: true,
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  last_counted_at: null,
}

describe('itemSchema', () => {
  const DETAIL = {
    id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
    name: 'Milho em conserva',
    sku: null,
    description: null,
    category: { id: UUID, name: 'Secos', is_active: true },
    group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
    unit: 'kg',
    base_unit: 'g',
    min_stock: '5.000',
    max_stock: '30.000',
    stock: '12.000',
    stock_level: 'ideal',
    average_cost: '10.7500',
    last_purchase_cost: '12.0000',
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

  it('accepts null costs and drops a leftover valuation_method', () => {
    // Inventory 10 · case 08
    expect(itemSchema.safeParse({ ...DETAIL, average_cost: null, last_purchase_cost: null }).success).toBe(true)
    const parsed = itemSchema.parse({ ...DETAIL, valuation_method: 'last_purchase' })
    expect(parsed).not.toHaveProperty('valuation_method')
    expect(parsed.last_purchase_cost).toBe('12.0000')
  })
})

describe('itemListSchema', () => {
  it('accepts the example of Inventory 03 and null values for the cook', () => {
    // case 01
    expect(itemListSchema.safeParse(ITEM).success).toBe(true)
    expect(itemListSchema.safeParse({ ...ITEM, average_cost: null, stock_value: null }).success).toBe(true)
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

describe('item kind (Inventory 13)', () => {
  it('refuses an item without kind', () => {
    // Inventory 13 · case 03
    const { kind: _kind, ...withoutKind } = ITEM
    expect(itemListSchema.safeParse(withoutKind).success).toBe(false)
    expect(itemListSchema.safeParse({ ...ITEM, kind: 'semi_prepared' }).success).toBe(true)
  })

  it('accepts a recipe by item without a cost (cook)', () => {
    // Inventory 13 · case 04
    const answer = {
      recipe: { id: UUID, code: 'REC-001', name: 'Molho Pomodoro', is_active: true },
      unit: 'kg',
      cost_per_unit: null,
    }
    expect(recipeByItemSchema.safeParse(answer).success).toBe(true)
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
    expect(readInventoryQuery({})).toEqual({ search: '', groupIds: [], categoryId: null, status: 'all', level: null, kind: null, resale: null, page: 1 })
  })

  it('reads every filter, the search trimmed', () => {
    // case 06
    expect(
      readInventoryQuery({ busca: ' tomate ', categoria: UUID, status: 'all', nivel: 'below_minimum', pagina: '3' }),
    ).toEqual({ search: 'tomate', groupIds: [], categoryId: UUID, status: 'all', level: 'below_minimum', kind: null, resale: null, page: 3 })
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

    expect(filters).toEqual({ search: 'x'.repeat(120), groupIds: [], categoryId: null, status: 'all', level: null, kind: null, resale: null, page: 1 })
  })

  it('reads every repeated grupo, valid, without duplicates', () => {
    // Inventory 49 · cases 01 and 02
    const OTHER = '5a1e2d3c-4b5a-4c6d-8e7f-1a2b3c4d5e6f'
    expect(readInventoryQuery({ grupo: [UUID, OTHER, UUID, 'abc'] }).groupIds).toEqual([UUID, OTHER])
    expect(readInventoryQuery({ grupo: UUID }).groupIds).toEqual([UUID])
    expect(readInventoryQuery({ grupo: 'abc' }).groupIds).toEqual([])
    expect(readInventoryQuery({}).groupIds).toEqual([])
  })

  it('keeps at most 10 groups', () => {
    // Inventory 49 · case 03
    const ids = Array.from({ length: 12 }, (_, index) => `00000000-0000-4000-8000-0000000000${String(index).padStart(2, '0')}`)
    expect(readInventoryQuery({ grupo: ids }).groupIds).toEqual(ids.slice(0, 10))
  })

  it('writes the groups as a repeated grupo, and nothing when there are none', () => {
    // Inventory 49 · case 04
    const OTHER = '5a1e2d3c-4b5a-4c6d-8e7f-1a2b3c4d5e6f'
    expect(toInventoryQuery({ ...readInventoryQuery({}), groupIds: [UUID, OTHER] })).toEqual({ grupo: [UUID, OTHER] })
    expect(toInventoryQuery({ ...readInventoryQuery({}), groupIds: [] })).toEqual({})
  })

  it('takes the first value of a repeated parameter', () => {
    // case 08
    expect(readInventoryQuery({ nivel: ['low', 'ideal'] }).level).toBe('low')
  })

  it('reads the kind from tipo, and an unknown tipo as every kind', () => {
    // Inventory 13 · case 01
    expect(readInventoryQuery({ tipo: 'semi-preparado' }).kind).toBe('semi_prepared')
    expect(readInventoryQuery({ tipo: 'bruto' }).kind).toBe('raw')
    expect(readInventoryQuery({ tipo: 'x' }).kind).toBeNull()
    expect(toInventoryQuery({ ...readInventoryQuery({}), kind: 'semi_prepared' })).toEqual({ tipo: 'semi-preparado' })
  })

  it('reads and writes the resale filter, an unknown value as both', () => {
    // Inventory 25 · case 04
    expect(readInventoryQuery({ revenda: 'sim' }).resale).toBe('sim')
    expect(readInventoryQuery({ revenda: 'nao' }).resale).toBe('nao')
    expect(readInventoryQuery({ revenda: 'x' }).resale).toBeNull()
    expect(toInventoryQuery({ ...readInventoryQuery({}), resale: 'sim' })).toEqual({ revenda: 'sim' })
    expect(toListParams({ ...readInventoryQuery({}), resale: 'sim' })).toMatchObject({ is_resale: true })
    expect(toListParams({ ...readInventoryQuery({}), resale: 'nao' })).toMatchObject({ is_resale: false })
    expect(toListParams(readInventoryQuery({}))).not.toHaveProperty('is_resale')
  })

  it('leaves the defaults out of the URL', () => {
    // case 09
    const defaults = readInventoryQuery({})
    expect(toInventoryQuery(defaults)).toEqual({})
    expect(toInventoryQuery({ ...defaults, status: 'all', page: 1 })).toEqual({})
    expect(toInventoryQuery({ ...defaults, status: 'active' })).toEqual({ status: 'active' })
  })
})
