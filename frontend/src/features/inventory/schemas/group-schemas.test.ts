import { describe, expect, it } from 'vitest'

import { categoryNotice, groupNotice, groupsNoun } from '../utils'
import { readGroupQuery, toGroupQuery } from './group-filters.schema'
import { groupDetailSchema, groupFormSchema, groupSchema } from './group.schema'

const GROUP = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Carnes e Aves',
  is_system: false,
  category_count: 3,
  item_count: 19,
  created_at: '2026-12-12T13:00:00Z',
  updated_at: '2026-12-12T13:00:00Z',
}

describe('group schemas', () => {
  it('requires is_system', () => {
    // case 01
    expect(groupSchema.safeParse(GROUP).success).toBe(true)
    const { is_system: _ignored, ...withoutSystem } = GROUP
    expect(groupSchema.safeParse(withoutSystem).success).toBe(false)
  })

  it('accepts a detail with no categories and with some', () => {
    // case 02
    expect(groupDetailSchema.safeParse({ ...GROUP, categories: [] }).success).toBe(true)
    const category = { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Aves', is_active: false, item_count: 0 }
    expect(groupDetailSchema.safeParse({ ...GROUP, categories: [category] }).success).toBe(true)
  })

  it('validates the group name of the form', () => {
    // case 03
    expect(groupFormSchema.parse({ name: '  Carnes  ' })).toEqual({ name: 'Carnes' })
    const message = (name: string) => groupFormSchema.safeParse({ name }).error?.issues[0]?.message
    expect(message('')).toBe('Informe o nome do grupo.')
    expect(message('   ')).toBe('Informe o nome do grupo.')
    expect(message('x'.repeat(81))).toBe('O nome pode ter no máximo 80 caracteres.')
  })

  it('reads and writes the filters of the URL', () => {
    // case 04
    expect(readGroupQuery({})).toEqual({ search: '', page: 1 })
    expect(readGroupQuery({ busca: ' carnes ', pagina: '2' })).toEqual({ search: 'carnes', page: 2 })
    expect(readGroupQuery({ busca: 'x'.repeat(90), pagina: '-1' })).toEqual({ search: 'x'.repeat(80), page: 1 })
    expect(readGroupQuery({ busca: ['carnes', 'ovos'], pagina: ['3', '4'] })).toEqual({ search: 'carnes', page: 3 })
    expect(toGroupQuery({ search: '', page: 1 })).toEqual({})
    expect(toGroupQuery({ search: 'carnes', page: 2 })).toEqual({ busca: 'carnes', pagina: '2' })
    expect(readGroupQuery(toGroupQuery({ search: 'carnes', page: 2 }))).toEqual({ search: 'carnes', page: 2 })
  })

  it('builds the nouns and the notices', () => {
    // case 05
    expect(groupsNoun(1)).toBe('grupo')
    expect(groupsNoun(6)).toBe('grupos')
    expect(groupNotice('created', 'Bebidas')).toBe('Bebidas foi criado.')
    expect(groupNotice('renamed', 'Bebidas')).toBe('Bebidas foi renomeado.')
    expect(groupNotice('deleted', 'Bebidas')).toBe('Bebidas foi excluído.')
    expect(categoryNotice('created', 'Aves')).toBe('Aves foi criada e adicionada ao grupo.')
    expect(categoryNotice('linked', 'Aves')).toBe('Aves foi vinculada ao grupo.')
    expect(categoryNotice('renamed', 'Aves')).toBe('Aves foi renomeada.')
    expect(categoryNotice('deactivated', 'Aves')).toBe('Aves foi inativada.')
    expect(categoryNotice('reactivated', 'Aves')).toBe('Aves foi reativada.')
    expect(categoryNotice('unlinked', 'Aves')).toBe('Aves foi desvinculada do grupo.')
  })
})
