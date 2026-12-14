import { describe, expect, it } from 'vitest'

import { readRecipeCategoryQuery, toRecipeCategoryQuery } from './category-filters.schema'
import { recipeCategoryFormSchema, recipeCategorySchema } from './category.schema'

const CATEGORY = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Massas',
  is_active: true,
  recipe_count: 4,
  groups: ['dish'],
  created_at: '2026-10-21T13:00:00Z',
  updated_at: '2026-10-21T13:00:00Z',
}

describe('recipe category schemas', () => {
  it('requires recipe_count', () => {
    // case 04
    expect(recipeCategorySchema.safeParse(CATEGORY).success).toBe(true)
    const { recipe_count: _removed, ...without } = CATEGORY
    expect(recipeCategorySchema.safeParse(without).success).toBe(false)
  })

  it('requires the groups, only the two known ones', () => {
    // Tech-spec 21 case 1
    const { groups: _removed, ...without } = CATEGORY
    expect(recipeCategorySchema.safeParse(without).success).toBe(false)
    expect(recipeCategorySchema.safeParse({ ...CATEGORY, groups: ['dish', 'production'] }).success).toBe(true)
    expect(recipeCategorySchema.safeParse({ ...CATEGORY, groups: ['bar'] }).success).toBe(false)
  })

  it('trims the name and limits it to 80 characters', () => {
    expect(recipeCategoryFormSchema.parse({ name: '  Massas ' }).name).toBe('Massas')
    expect(recipeCategoryFormSchema.safeParse({ name: '   ' }).success).toBe(false)
    expect(recipeCategoryFormSchema.safeParse({ name: 'x'.repeat(81) }).success).toBe(false)
  })
})

describe('recipe category filters in the URL', () => {
  it('falls back to the defaults field by field', () => {
    // case 05
    expect(readRecipeCategoryQuery({})).toEqual({ group: 'dish', search: '', status: null, page: 1 })
    expect(readRecipeCategoryQuery({ busca: 'x'.repeat(90), status: 'deleted', pagina: '0', grupo: 'bar' })).toEqual({
      group: 'dish',
      search: 'x'.repeat(80),
      status: null,
      page: 1,
    })
    expect(readRecipeCategoryQuery({ busca: ' massa ', status: ['inactive', 'active'], pagina: '2', grupo: 'producao' })).toEqual({
      group: 'production',
      search: 'massa',
      status: 'inactive',
      page: 2,
    })
  })

  it('leaves the defaults out of the URL', () => {
    expect(toRecipeCategoryQuery({ group: 'dish', search: '', status: null, page: 1 })).toEqual({})
    expect(toRecipeCategoryQuery({ group: 'production', search: 'massa', status: 'active', page: 3 })).toEqual({
      grupo: 'producao',
      busca: 'massa',
      status: 'active',
      pagina: '3',
    })
  })
})
