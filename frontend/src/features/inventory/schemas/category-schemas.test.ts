import { describe, expect, it } from 'vitest'

import { suggestedNotice } from '../utils'
import { readCategoryQuery, toCategoryQuery } from './category-filters.schema'
import { categoryFormSchema, categorySchema, suggestedCategoriesSchema } from './category.schema'

const CATEGORY = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Laticínios',
  is_active: true,
  item_count: 12,
  created_at: '2026-10-07T13:00:00Z',
  updated_at: '2026-10-07T13:00:00Z',
}

describe('category schemas', () => {
  it('requires item_count', () => {
    // case 01
    expect(categorySchema.safeParse(CATEGORY).success).toBe(true)
    const { item_count: _ignored, ...withoutCount } = CATEGORY
    expect(categorySchema.safeParse(withoutCount).success).toBe(false)
  })

  it('accepts suggested categories with nothing created', () => {
    // case 02
    expect(suggestedCategoriesSchema.safeParse({ created: [], skipped: ['Carnes'] }).success).toBe(true)
  })

  it('validates the category name of the form', () => {
    // case 03
    expect(categoryFormSchema.parse({ name: '  Carnes  ' })).toEqual({ name: 'Carnes' })
    const message = (name: string) => categoryFormSchema.safeParse({ name }).error?.issues[0]?.message
    expect(message('')).toBe('Informe o nome da categoria.')
    expect(message('   ')).toBe('Informe o nome da categoria.')
    expect(message('x'.repeat(81))).toBe('O nome pode ter no máximo 80 caracteres.')
  })

  it('reads and writes the filters of the URL', () => {
    // case 04
    expect(readCategoryQuery({})).toEqual({ search: '', status: null, page: 1 })
    expect(readCategoryQuery({ busca: ' carnes ', status: 'inactive', pagina: '2' })).toEqual({
      search: 'carnes',
      status: 'inactive',
      page: 2,
    })
    expect(readCategoryQuery({ busca: 'x'.repeat(90), status: 'deleted', pagina: '-1' })).toEqual({
      search: 'x'.repeat(80),
      status: null,
      page: 1,
    })
    expect(readCategoryQuery({ status: ['active', 'inactive'] }).status).toBe('active')
    expect(toCategoryQuery({ search: '', status: null, page: 1 })).toEqual({})
  })

  it('builds the notice of the suggested categories', () => {
    // case 05
    const created = (count: number) => Array.from({ length: count }, () => CATEGORY)
    const skipped = (count: number) => Array.from({ length: count }, () => 'Carnes')

    expect(suggestedNotice({ created: created(6), skipped: [] })).toBe('6 categorias sugeridas foram criadas.')
    expect(suggestedNotice({ created: created(4), skipped: skipped(2) })).toBe(
      '4 categorias sugeridas foram criadas. 2 já existiam.',
    )
    expect(suggestedNotice({ created: created(1), skipped: skipped(5) })).toBe(
      '1 categoria sugerida foi criada. 5 já existiam.',
    )
    expect(suggestedNotice({ created: [], skipped: skipped(6) })).toBe('Todas as categorias sugeridas já existem.')
  })
})
