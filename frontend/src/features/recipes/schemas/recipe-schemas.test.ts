import { describe, expect, it } from 'vitest'

import { toListParams } from '../service'
import type { RecipesFilters } from '../types'
import { readRecipesQuery, toRecipesQuery } from './filters.schema'
import { recipeListItemSchema } from './recipe-list.schema'

const UUID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'

const DISH = {
  id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  code: 'REC-001',
  name: 'Pizza Margherita',
  recipe_type: 'final_dish',
  category: { id: UUID, name: 'Massas', is_active: true },
  is_active: true,
  cost_per_portion: '26.80',
  menu_price: '89.00',
  cmv_percent: '30.1',
  health: 'balanced',
  missing_cost: false,
  has_shelf_life: null,
  consolidated_cost: '32.30',
  yield_quantity: '1.000',
  yield_unit: 'un',
  cost_per_unit: null,
  shelf_lives: null,
}

const DEFAULTS: RecipesFilters = { search: '', categoryId: null, type: null, status: null, health: null, page: 1 }

describe('recipe list schemas', () => {
  it('accepts a sub-recipe without price, CMV and health', () => {
    // case 01
    const sub = { ...DISH, recipe_type: 'sub_recipe', menu_price: null, cmv_percent: null, health: null, has_shelf_life: false }
    expect(recipeListItemSchema.safeParse(sub).success).toBe(true)
    expect(recipeListItemSchema.safeParse({ ...DISH, health: 'healthy' }).success).toBe(false)
  })

  it('reads the cost of the whole recipe, the yield and the shelf lives (Tech-spec 31 §5)', () => {
    const sub = {
      ...DISH,
      recipe_type: 'sub_recipe',
      consolidated_cost: '35.50',
      yield_quantity: '2.500',
      yield_unit: 'kg',
      cost_per_unit: '14.2000',
      shelf_lives: [{ name: 'Refrigerado', shelf_life: { value: 3, unit: 'days', hours: 72 } }],
    }
    expect(recipeListItemSchema.safeParse(sub).success).toBe(true)
    // The backend goes first: a list without the new fields is an error, not a silent "—"
    const { consolidated_cost: _, ...old } = sub
    expect(recipeListItemSchema.safeParse(old).success).toBe(false)
  })
})

describe('recipe filters in the URL', () => {
  const APP = { ...DEFAULTS, type: 'final_dish' as const }

  it('reads the known values and ignores the others', () => {
    // case 02; Tech-spec 21 case 2: the tab of the app defaults to final dishes
    expect(readRecipesQuery({ saude: 'alerta', tipo: 'x' })).toEqual({ ...APP, health: 'alert' })
    // Tech-spec 36 case 12
    expect(readRecipesQuery({ saude: 'custo-incompleto' })).toEqual({ ...APP, health: 'incomplete' })
    expect(readRecipesQuery({ saude: 'ruim' })).toEqual(APP)
    expect(
      readRecipesQuery({ busca: ' molho ', categoria: UUID, tipo: 'sub-receita', status: 'inativas', pagina: '2' }),
    ).toEqual({ search: 'molho', categoryId: UUID, type: 'sub_recipe', status: 'inactive', health: null, page: 2 })
    expect(readRecipesQuery({ categoria: 'abc', status: 'todas', pagina: '0', busca: 'x'.repeat(130) })).toEqual({
      ...APP,
      search: 'x'.repeat(120),
    })
  })

  it('keeps the old links valid: tipo=prato is the default tab and tipo=sub-receita the other', () => {
    expect(readRecipesQuery({ tipo: 'prato' }).type).toBe('final_dish')
    expect(readRecipesQuery({ tipo: ['sub-receita', 'prato'] }).type).toBe('sub_recipe')
  })

  it('lists every type on the device, which has no tabs', () => {
    expect(readRecipesQuery({}, { device: true }).type).toBeNull()
    expect(readRecipesQuery({ tipo: 'sub-receita' }, { device: true }).type).toBe('sub_recipe')
  })

  it('writes only what differs from the defaults', () => {
    expect(toRecipesQuery(APP)).toEqual({})
    expect(toRecipesQuery({ ...APP, type: 'sub_recipe', status: 'active', page: 3 })).toEqual({
      tipo: 'sub-receita',
      status: 'ativas',
      pagina: '3',
    })
    expect(toRecipesQuery({ ...APP, health: 'profitable' })).toEqual({ saude: 'lucrativo' })
    expect(toRecipesQuery({ ...APP, health: 'incomplete' })).toEqual({ saude: 'custo-incompleto' })
  })

  it('writes tipo=prato on the device, where null is "every type"', () => {
    expect(toRecipesQuery(DEFAULTS, { device: true })).toEqual({})
    expect(toRecipesQuery({ ...DEFAULTS, type: 'final_dish' }, { device: true })).toEqual({ tipo: 'prato' })
  })
})

describe('toListParams', () => {
  it('sends no status for "all" and only the filled filters', () => {
    // case 04
    expect(toListParams(DEFAULTS)).toEqual({ page: 1, page_size: 20 })
    expect(
      toListParams({ search: ' molho ', categoryId: UUID, type: 'sub_recipe', status: 'inactive', health: 'alert', page: 2 }),
    ).toEqual({ page: 2, page_size: 20, search: 'molho', category_id: UUID, recipe_type: 'sub_recipe', status: 'inactive', health: 'alert' })
  })
})
