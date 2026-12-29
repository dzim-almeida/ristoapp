import { describe, expect, it } from 'vitest'

import { categoryFormSchema, categorySchema } from './category.schema'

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

  it('validates the category name of the form', () => {
    // case 03
    expect(categoryFormSchema.parse({ name: '  Carnes  ' })).toEqual({ name: 'Carnes' })
    const message = (name: string) => categoryFormSchema.safeParse({ name }).error?.issues[0]?.message
    expect(message('')).toBe('Informe o nome da categoria.')
    expect(message('   ')).toBe('Informe o nome da categoria.')
    expect(message('x'.repeat(81))).toBe('O nome pode ter no máximo 80 caracteres.')
  })
})
