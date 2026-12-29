import { describe, expect, it } from 'vitest'

import { FULL_PREVIEW, NEW_CHEESE, CHEESE, unitChangeRecipe } from '../components/unit-change.fixtures'
import {
  correctedRecipes,
  parseUnitChange,
  quantityError,
  recipeError,
  unitChangedSchema,
  unitChangePreviewSchema,
} from './unit-change.schema'

const POSITIVE = 'Informe uma quantidade maior que zero.'

describe('unit change schema', () => {
  it('reads the answers of the API', () => {
    expect(unitChangePreviewSchema.parse(FULL_PREVIEW)).toEqual(FULL_PREVIEW)
    expect(unitChangePreviewSchema.safeParse({ ...FULL_PREVIEW, blocks: undefined }).success).toBe(false)
    expect(unitChangedSchema.parse({ old_item_id: CHEESE.id, item: NEW_CHEESE }).item.replaces?.name).toBe('Queijo (kg)')
  })

  it('takes or refuses a typed quantity as the other fields do', () => {
    // case 1
    expect(quantityError('12.345', 'un')).toBeNull()
    expect(quantityError('12.3450', 'un')).toBeNull()
    expect(quantityError('200.000', 'g')).toBeNull()
    for (const wrong of ['0', '0.000', '-1', '1,5', '']) expect(quantityError(wrong, 'un')).toBe(POSITIVE)
    expect(quantityError('12.3456', 'un')).toContain('até 3')
    expect(quantityError('200.5', 'g')).toContain('sem casas decimais')
    expect(quantityError('1000000', 'un')).toBe('A quantidade pode ir até 999.999,999.')
  })

  it('asks what the stock is worth, or what one new unit is worth', () => {
    const typed = { unit: 'un' as const, quantity: '50.000', equivalentUnit: 'g' as const }
    expect(parseUnitChange(typed, true).conversion).toEqual({ unit: 'un', new_quantity: '50.000' })
    expect(parseUnitChange(typed, false).conversion).toEqual({ unit: 'un', equivalent: { quantity: '50.000', unit: 'g' } })
    // The places are the ones of the unit the number is in
    expect(parseUnitChange({ ...typed, quantity: '1.5' }, true).error).toBeNull()
    expect(parseUnitChange({ ...typed, quantity: '1.5' }, false).error).toContain('sem casas decimais')
    expect(parseUnitChange({ ...typed, quantity: null }, true)).toEqual({ conversion: null, error: null })
    expect(parseUnitChange({ ...typed, unit: null }, true)).toEqual({ conversion: null, error: null })
  })

  it('sends only the quantities the person changed', () => {
    const same = unitChangeRecipe()
    const zero = unitChangeRecipe({ recipe_id: '33333333-3333-4333-8333-333333333333', new_quantity: '0.000', is_zero: true })
    const typed = { [same.recipe_id]: '1.0', [zero.recipe_id]: '0.500' }
    expect(correctedRecipes([same, zero], typed)).toEqual([{ recipe_id: zero.recipe_id, quantity: '0.500' }])
    expect(recipeError(zero, {})).toBe('A quantidade ficou zerada. Informe a nova.')
    expect(recipeError(zero, typed)).toBeNull()
    expect(recipeError(same, { [same.recipe_id]: null })).toBe(POSITIVE)
  })
})
