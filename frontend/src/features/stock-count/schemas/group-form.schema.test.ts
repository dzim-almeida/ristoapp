import { describe, expect, it } from 'vitest'

import { groupFormSchema, toGroupBody } from './group-form.schema'

const item = (n: number, isActive = true) => ({
  id: `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`,
  name: `Insumo ${n}`,
  category: 'Bebidas',
  unit: 'un',
  isActive,
})
const valid = { name: 'Bebidas do Salão', description: '', items: [item(1), item(2)] }

function errors(values: unknown): string[] {
  const result = groupFormSchema.safeParse(values)
  return result.success ? [] : result.error.issues.map((issue) => issue.message)
}

describe('groupFormSchema', () => {
  it('accepts a valid group and trims the name', () => {
    expect(groupFormSchema.parse({ ...valid, name: '  Bebidas do Salão ' }).name).toBe('Bebidas do Salão')
  })

  it.each([
    ['an empty name', { ...valid, name: '  ' }, 'Informe o nome do grupo.'],
    ['a one-letter name', { ...valid, name: 'B' }, 'O nome precisa ter ao menos 2 caracteres.'],
    ['a 121-letter name', { ...valid, name: 'x'.repeat(121) }, 'O nome pode ter até 120 caracteres.'],
    ['a 1001-letter description', { ...valid, description: 'x'.repeat(1001) }, 'A descrição pode ter até 1000 caracteres.'],
    ['an empty list', { ...valid, items: [] }, 'Adicione ao menos um insumo para salvar o grupo.'],
    ['501 items', { ...valid, items: Array.from({ length: 501 }, (_, n) => item(n)) }, 'O grupo pode ter até 500 insumos.'],
    ['a repeated item', { ...valid, items: [item(1), item(1)] }, 'Há insumos repetidos no grupo.'],
  ])('refuses %s', (_case, values, message) => {
    // Stock-Count 08 · case 02
    expect(errors(values)).toContain(message)
  })

  it('refuses a list with an inactive item', () => {
    // Stock-Count 08 · case 03
    expect(errors({ ...valid, items: [item(1), item(2, false)] })).toContain('Insumo inativo: remova para salvar')
  })

  it('builds the body: item_ids in order and a blank description as null', () => {
    const values = groupFormSchema.parse({ ...valid, items: [item(2), item(1)] })

    expect(toGroupBody(values)).toEqual({ name: 'Bebidas do Salão', description: null, item_ids: [item(2).id, item(1).id] })
  })
})
