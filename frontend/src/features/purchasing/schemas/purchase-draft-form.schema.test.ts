import { describe, expect, it } from 'vitest'

import { line } from '../purchase.fixtures'
import { purchaseDraftFormSchema } from './purchase-draft-form.schema'

const base = { name: 'Compra da semana', description: '', lines: [line()] }

function issues(values: unknown): Record<string, string> {
  const result = purchaseDraftFormSchema.safeParse(values)
  if (result.success) return {}
  return Object.fromEntries(result.error.issues.map((issue) => [issue.path.join('.'), issue.message]))
}

describe('purchase draft form (Purchasing 06 §7.3)', () => {
  it('accepts a valid form', () => {
    expect(issues(base)).toEqual({})
  })

  it('refuses a name of 1 or 121 characters and one of spaces only', () => {
    // case 15
    for (const name of ['A', 'a'.repeat(121), '    ']) expect(issues({ ...base, name }).name).toBe('Informe o nome da compra, com 2 a 120 caracteres.')
  })

  it('refuses a description of 501 characters', () => {
    // case 16
    expect(issues({ ...base, description: 'd'.repeat(501) }).description).toBe('Use no máximo 500 caracteres.')
  })

  it('asks for the quantity of a blank or zero line', () => {
    // case 17
    expect(issues({ ...base, lines: [line({ quantity: '' })] })['lines.0.quantity']).toBe('Informe a quantidade.')
    expect(issues({ ...base, lines: [line({ quantity: '0' })] })['lines.0.quantity']).toBe('Informe a quantidade.')
  })

  it('wants whole numbers in g, ml, un and packages, and lets 1.5 kg pass', () => {
    // case 18
    expect(issues({ ...base, lines: [line({ quantity: '1.5', measure: 'unit:g' })] })['lines.0.quantity']).toBe('Use um número inteiro de g.')
    expect(issues({ ...base, lines: [line({ quantity: '1.5', measure: 'package:p' })] })['lines.0.quantity']).toBe('Use um número inteiro de embalagens.')
    expect(issues({ ...base, lines: [line({ quantity: '1.500', measure: 'unit:kg' })] })).toEqual({})
  })

  it('refuses 101 lines', () => {
    // case 19
    const many = Array.from({ length: 101 }, (_, index) => line({ key: `k${index}` }))
    expect(issues({ ...base, lines: many }).lines).toBe('Limite de 100 insumos por compra.')
  })
})
