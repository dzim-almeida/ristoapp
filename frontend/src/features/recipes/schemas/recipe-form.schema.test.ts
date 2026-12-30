import { describe, expect, it } from 'vitest'

import type { CompositionLineValues, Recipe, RecipeFormValues } from '../types'
import { recipeLineSchema } from './recipe.schema'
import {
  prepMinutes,
  recipeCopyValues,
  recipeFormDefaults,
  recipeFormSchema,
  recipeFormValues,
  toCostingPayload,
  toFormField,
  toRecipeBody,
  toRecipePatch,
} from './recipe-form.schema'

const CATEGORY_ID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'
const ARROZ = '3fa85f64-5717-4562-b3fc-2c963f66afa6'
const COGUMELO = '65fe7946-bb26-4a36-9c59-322acdeb072b'

function line(overrides: Partial<CompositionLineValues> = {}): CompositionLineValues {
  return {
    itemId: ARROZ,
    itemName: 'Arroz Arbóreo',
    itemUnit: 'kg',
    kind: 'raw',
    subRecipeId: null,
    isActive: true,
    unit: 'kg',
    gross: '0.120',
    net: '0.120',
    factor: '1.00',
    lastEdited: 'factor',
    ...overrides,
  }
}

/** The risotto of the Figma (398:493). */
function risoto(overrides: Partial<RecipeFormValues> = {}): RecipeFormValues {
  return {
    ...recipeFormDefaults(),
    name: 'Risoto de Cogumelos Trufado',
    categoryId: CATEGORY_ID,
    servingContainer: 'Bowl Porcelana 500ml',
    yieldQuantity: '0.350',
    yieldUnit: 'kg',
    portions: '1',
    items: [line(), line({ itemId: COGUMELO, itemName: 'Mix de Cogumelos', gross: '0.080', net: '0.070', factor: '1.14', lastEdited: 'net' })],
    steps: ['', 'Refogar o arroz', '  '],
    prepTime: { hours: '00', minutes: '35' },
    laborCost: '3.50',
    additionalCosts: '1.80',
    otherFees: '1.20',
    markup: '2.80',
    menuPrice: '42.00',
    ...overrides,
  }
}

function errors(values: RecipeFormValues): Record<string, string> {
  const result = recipeFormSchema.safeParse(values)
  const map: Record<string, string> = {}
  for (const issue of result.error?.issues ?? []) map[issue.path.join('.')] ??= issue.message
  return map
}

describe('recipe form rules', () => {
  it('accepts the risotto of the Figma', () => {
    expect(errors(risoto())).toEqual({})
  })

  it('shows each message of §6.2 on its field', () => {
    // case 05
    expect(errors(risoto({ name: 'R' })).name).toBe('Informe o nome do prato.')
    expect(errors(risoto({ categoryId: null })).categoryId).toBe('Escolha a categoria.')
    // Tech-spec 14: a dish is one dish, it has no yield to inform
    expect(errors(risoto({ yieldQuantity: null })).yieldQuantity).toBeUndefined()
    expect(errors(risoto({ portions: '0' })).portions).toBe('Informe um número de porções entre 1 e 9999.')
    expect(errors(risoto({ portions: '10000' })).portions).toBe('Informe um número de porções entre 1 e 9999.')
    expect(errors(risoto({ items: [] })).items).toBe('Inclua ao menos um insumo na composição.')
    expect(errors(risoto({ items: [line({ gross: null })] }))['items.0.gross']).toBe('Informe a quantidade bruta.')
    expect(errors(risoto({ items: [line({ net: '0.200', lastEdited: 'net' })] }))['items.0.net']).toBe(
      'A quantidade líquida não pode ser maior que a bruta.',
    )
    expect(errors(risoto({ items: [line({ factor: '0.90' })] }))['items.0.factor']).toBe(
      'O fator de correção não pode ser menor que 1,00.',
    )
    expect(errors(risoto({ markup: null })).markup).toBe('Informe o markup.')
    expect(errors(risoto({ menuPrice: '0' })).menuPrice).toBe('Informe o preço de venda.')
    expect(errors(risoto({ prepTime: { hours: '01', minutes: '75' } })).prepTime).toBe('Os minutos vão de 0 a 59.')
  })
})

describe('toRecipeBody', () => {
  it('sends each line with the value typed last, decimals with a point', () => {
    // case 06
    const body = toRecipeBody(risoto())

    expect(body.items).toEqual([
      { inventory_item_id: ARROZ, unit: 'kg', gross_quantity: '0.120', correction_factor: '1.00' },
      { inventory_item_id: COGUMELO, unit: 'kg', gross_quantity: '0.080', net_quantity: '0.070' },
    ])
    expect(body).toMatchObject({ recipe_type: 'final_dish', portions: 1, menu_price: '42.00' })
    // Tech-spec 14 · case 3: the API fills the yield of a dish (1 un)
    expect(body).not.toHaveProperty('yield_quantity')
    expect(body).not.toHaveProperty('yield_unit')
  })

  it('leaves the blank steps out', () => {
    // case 07
    expect(toRecipeBody(risoto()).steps).toEqual(['Refogar o arroz'])
  })

  it('sends the preparation time in minutes', () => {
    // case 08
    expect(prepMinutes({ hours: '0', minutes: '35' })).toBe(35)
    expect(prepMinutes({ hours: '01', minutes: '05' })).toBe(65)
    expect(prepMinutes({ hours: '0', minutes: '0' })).toBeNull()
    expect(prepMinutes({ hours: '', minutes: '' })).toBeNull()
  })
})

describe('toRecipePatch', () => {
  const RECIPE: Recipe = {
    id: '11111111-1111-4111-8111-111111111111',
    code: 'REC-004',
    recipe_type: 'final_dish',
    name: 'Risoto de Cogumelos Trufado',
    category: { id: CATEGORY_ID, name: 'Pratos Principais', is_active: true },
    is_active: true,
    serving_container: 'Bowl Porcelana 500ml',
    description: null,
    yield_quantity: '0.350',
    yield_unit: 'kg',
    portions: 1,
    prep_time_minutes: 35,
    inventory_item: null,
    items: [
      {
        id: '22222222-2222-4222-8222-222222222222',
        position: 1,
        inventory_item: { id: ARROZ, name: 'Arroz Arbóreo', kind: 'raw', unit: 'kg', is_active: true, stock_level: 'critical', sub_recipe_id: null },
        unit: 'kg',
        gross_quantity: '0.120',
        net_quantity: '0.120',
        correction_factor: '1.0000',
        cost: '1.48',
        missing_cost: false,
      },
    ],
    steps: [{ position: 1, text: 'Refogar o arroz' }],
    shelf_lives: [],
    missing_cost: false,
    financials: {
      ingredients_cost: '7.73',
      cost_per_portion: '7.73',
      labor_cost: '3.50',
      additional_costs: '1.80',
      other_fees: '1.20',
      consolidated_cost: '14.23',
      consolidated_cost_per_portion: '14.23',
      markup: '2.80',
      suggested_price: '39.84',
      menu_price: '42.00',
      profit: '27.77',
      margin_percent: '66.1',
      margin_band: 'target',
      cmv_percent: '18.4',
      health: 'profitable',
    },
    created_at: '2026-10-22T15:00:00Z',
    updated_at: '2026-10-22T15:00:00Z',
  }

  it('sends only the price when only the price changed', () => {
    // case 09
    const values = recipeFormValues(RECIPE)
    expect(toRecipePatch(RECIPE, values)).toEqual({})
    expect(toRecipePatch(RECIPE, { ...values, menuPrice: '45.00' })).toEqual({ menu_price: '45.00' })
  })

  it('reads a line with and without the stock level (Tech-spec 19 · case 1)', () => {
    const withLevel = RECIPE.items[0]!
    const { stock_level: _level, ...withoutLevel } = withLevel.inventory_item

    expect(recipeLineSchema.parse(withLevel).inventory_item.stock_level).toBe('critical')
    expect(recipeLineSchema.parse({ ...withLevel, inventory_item: withoutLevel }).inventory_item.stock_level).toBeUndefined()
  })

  it('keeps the recipe of a preparation in its line, for the link (Tech-spec 37 · case 9)', () => {
    const [saved] = RECIPE.items
    const item = { ...saved!.inventory_item, kind: 'semi_prepared' as const, sub_recipe_id: RECIPE.id }

    expect(recipeFormValues({ ...RECIPE, items: [{ ...saved!, inventory_item: item }] }).items[0]!.subRecipeId).toBe(RECIPE.id)
    expect(recipeFormValues(RECIPE).items[0]!.subRecipeId).toBeNull()
  })

  it('sends the whole composition when a line changed', () => {
    const values = recipeFormValues(RECIPE)
    const patch = toRecipePatch(RECIPE, { ...values, items: [{ ...values.items[0]!, gross: '0.150' }] })

    expect(patch).toEqual({ items: [{ inventory_item_id: ARROZ, unit: 'kg', gross_quantity: '0.150', net_quantity: '0.120' }] })
  })
})

describe('preview and errors', () => {
  it('previews only the complete lines and the filled values', () => {
    const payload = toCostingPayload(risoto({ items: [line(), line({ itemId: COGUMELO, gross: null })], menuPrice: null }))

    expect(payload.items).toEqual([{ inventory_item_id: ARROZ, unit: 'kg', gross_quantity: '0.120' }])
    expect(payload).not.toHaveProperty('menu_price')
    expect(payload.markup).toBe('2.80')
  })

  it('maps the API fields to the form', () => {
    expect(toFormField('items.1.inventory_item_id')).toBe('items[1]')
    expect(toFormField('items')).toBe('items')
    expect(toFormField('category_id')).toBe('categoryId')
    expect(toFormField('menu_price')).toBe('menuPrice')
    expect(toFormField('unknown')).toBeNull()
  })
})

describe('sub-recipe (Tech-spec 08)', () => {
  /** The Molho Pomodoro of Tech-spec 02 §10. */
  function molho(overrides: Partial<RecipeFormValues> = {}): RecipeFormValues {
    return risoto({
      recipeType: 'sub_recipe',
      name: 'Molho Pomodoro Rústico Base',
      yieldQuantity: '2.500',
      portions: '10',
      controlUnit: 'kg',
      laborCost: '5.00',
      lossesCost: '0.00',
      initialStock: '2.500',
      minStock: '1.000',
      maxStock: '5.000',
      servingContainer: '',
      shelfLives: [{ modeId: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41', value: '3', unit: 'days', maxHours: 120 }],
      ...overrides,
    })
  }

  it('asks a maximum above the minimum', () => {
    // case 01
    expect(errors(molho({ maxStock: '1.000' })).maxStock).toBe('O estoque máximo deve ser maior que o mínimo.')
    expect(errors(molho({ minStock: null })).minStock).toBe('Informe o estoque mínimo.')
    expect(errors(molho({ controlUnit: null })).controlUnit).toBe('Escolha a unidade de controle.')
    expect(errors(molho({ name: '' })).name).toBe('Informe o nome do preparo.')
    // No markup nor price for a sub-recipe (decision 22)
    expect(errors(molho({ markup: null, menuPrice: null }))).toEqual({})
    expect(errors(molho({ yieldQuantity: '0' })).yieldQuantity).toBe('Informe o rendimento.')
  })

  it('builds the body of a sub-recipe without the fields of a dish', () => {
    // case 02
    const body = toRecipeBody(molho())

    expect(body).toMatchObject({
      recipe_type: 'sub_recipe',
      control_unit: 'kg',
      yield_quantity: '2.500',
      portions: 10,
      labor_cost: '5.00',
      losses_cost: '0.00',
      min_stock: '1.000',
      max_stock: '5.000',
      initial_stock: '2.500',
    })
    for (const field of ['yield_unit', 'serving_container', 'additional_costs', 'other_fees', 'markup', 'menu_price']) {
      expect(body).not.toHaveProperty(field)
    }
  })

  it('patches only the name, never the stock nor the unit', () => {
    // case 03
    const RECIPE: Recipe = {
      id: '11111111-1111-4111-8111-111111111111',
      code: 'REC-007',
      recipe_type: 'sub_recipe',
      name: 'Molho Pomodoro Rústico Base',
      category: { id: CATEGORY_ID, name: 'Bases, Molhos & Caldos', is_active: true },
      is_active: true,
      serving_container: null,
      description: null,
      yield_quantity: '2.500',
      yield_unit: 'kg',
      portions: 10,
      prep_time_minutes: null,
      inventory_item: { id: '44444444-4444-4444-8444-444444444444', unit: 'kg', is_active: true },
      items: [],
      steps: [],
      shelf_lives: [],
      missing_cost: false,
      financials: {
        ingredients_cost: '25.90',
        cost_per_portion: '2.59',
        ingredients_cost_per_unit: '10.3600',
        labor_cost: '5.00',
        losses_cost: '0.00',
        consolidated_cost: '30.90',
        cost_per_unit: '12.3600',
        cost_per_dose: '3.09',
      },
      created_at: '2026-10-22T15:00:00Z',
      updated_at: '2026-10-22T15:00:00Z',
    }
    const values = recipeFormValues(RECIPE)
    expect(values.controlUnit).toBe('kg')
    expect(toRecipePatch(RECIPE, values)).toEqual({})
    expect(toRecipePatch(RECIPE, { ...values, name: 'Molho Pomodoro', minStock: '9.000', controlUnit: 'l' })).toEqual({ name: 'Molho Pomodoro' })
  })

  it('previews with the unit of control and the losses', () => {
    const payload = toCostingPayload(molho({ lossesCost: '1.50' }))

    expect(payload).toMatchObject({ recipe_type: 'sub_recipe', control_unit: 'kg', losses_cost: '1.50' })
    expect(payload).not.toHaveProperty('markup')
  })
})

describe('recipeCopyValues (Tech-spec 37 §6.6)', () => {
  const PRATOS = { id: CATEGORY_ID, name: 'Pratos Principais', is_active: true }
  const DISH: Recipe = {
    id: '11111111-1111-4111-8111-111111111111',
    code: 'REC-004',
    recipe_type: 'final_dish',
    name: 'Risoto',
    category: PRATOS,
    is_active: true,
    serving_container: 'Bowl',
    description: 'Cremoso',
    yield_quantity: '0.350',
    yield_unit: 'kg',
    portions: 1,
    prep_time_minutes: 35,
    inventory_item: null,
    items: [
      {
        id: '22222222-2222-4222-8222-222222222222',
        position: 1,
        inventory_item: { id: ARROZ, name: 'Arroz Arbóreo', kind: 'raw', unit: 'kg', is_active: false, sub_recipe_id: null },
        unit: 'kg',
        gross_quantity: '0.120',
        net_quantity: '0.120',
        correction_factor: '1.0000',
        cost: '1.48',
        missing_cost: false,
      },
    ],
    steps: [{ position: 1, text: 'Refogar o arroz' }],
    shelf_lives: [],
    missing_cost: false,
    financials: {
      ingredients_cost: '7.73',
      cost_per_portion: '7.73',
      labor_cost: '3.50',
      additional_costs: '1.80',
      other_fees: '1.20',
      consolidated_cost: '14.23',
      consolidated_cost_per_portion: '14.23',
      markup: '2.80',
      suggested_price: '39.84',
      menu_price: '42.00',
      profit: '27.77',
      margin_percent: '66.1',
      margin_band: 'target',
      cmv_percent: '18.4',
      health: 'profitable',
    },
    created_at: '2026-10-22T15:00:00Z',
    updated_at: '2026-10-22T15:00:00Z',
  }
  const PREPARATION: Recipe = {
    ...DISH,
    recipe_type: 'sub_recipe',
    name: 'Molho',
    serving_container: null,
    yield_quantity: '2.500',
    portions: 10,
    inventory_item: { id: '44444444-4444-4444-8444-444444444444', unit: 'l', is_active: true },
    shelf_lives: [
      {
        conservation_mode_id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41',
        name: 'Refrigerado',
        temperature_range: 'até 4 °C',
        is_active: true,
        shelf_life: { value: 3, unit: 'days', hours: 72 },
        max_shelf_life: { value: 5, unit: 'days', hours: 120 },
      },
    ],
    financials: {
      ingredients_cost: '25.90',
      cost_per_portion: '2.59',
      ingredients_cost_per_unit: '10.3600',
      labor_cost: '5.00',
      losses_cost: '1.00',
      consolidated_cost: '31.90',
      cost_per_unit: '12.7600',
      cost_per_dose: '3.19',
    },
  }

  it('copies a dish, with the old fees inside the additional costs (case 12)', () => {
    const copy = recipeCopyValues(DISH, [CATEGORY_ID])

    expect(copy).toMatchObject({
      recipeType: 'final_dish',
      name: 'Cópia de Risoto',
      categoryId: CATEGORY_ID,
      description: 'Cremoso',
      servingContainer: 'Bowl',
      prepTime: { hours: '00', minutes: '35' },
      steps: ['Refogar o arroz'],
      laborCost: '3.50',
      additionalCosts: '3.00',
      otherFees: null,
      menuPrice: '42.00',
      yieldQuantity: null,
    })
    // An inactive ingredient comes along, for the person to change
    expect(copy.items).toMatchObject([{ itemId: ARROZ, gross: '0.120', isActive: false }])
    expect(errors(copy)).toEqual({})
  })

  it('copies a preparation with its shelf life and without stock (case 13)', () => {
    const copy = recipeCopyValues(PREPARATION, [CATEGORY_ID])

    expect(copy).toMatchObject({
      recipeType: 'sub_recipe',
      controlUnit: 'l',
      yieldQuantity: '2.500',
      portions: '10',
      lossesCost: '1.00',
      initialStock: null,
      minStock: null,
      maxStock: null,
      shelfLives: [{ value: '3', unit: 'days', maxHours: 120 }],
    })
    expect(Object.keys(errors(copy)).sort()).toEqual(['maxStock', 'minStock'])
  })

  it('leaves an inactive or out of group category to choose, and cuts the name (case 13)', () => {
    expect(recipeCopyValues({ ...DISH, category: { ...PRATOS, is_active: false } }, null).categoryId).toBeNull()
    expect(recipeCopyValues(DISH, []).categoryId).toBeNull()
    // The options did not load: the API checks the category
    expect(recipeCopyValues(DISH, null).categoryId).toBe(CATEGORY_ID)
    expect(recipeCopyValues({ ...DISH, name: 'a'.repeat(120) }, null).name).toHaveLength(120)
  })
})
