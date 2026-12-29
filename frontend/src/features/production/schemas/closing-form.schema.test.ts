import { describe, expect, it } from 'vitest'

import { cancelFormSchema, completeFormSchema } from './closing-form.schema'

const messages = (input: Parameters<typeof cancelFormSchema.safeParse>[0]) => {
  const result = cancelFormSchema.safeParse(input)
  return result.success ? {} : Object.fromEntries(result.error.issues.map((issue) => [String(issue.path[0]), issue.message]))
}

describe('closing forms', () => {
  it('refuses a loss without category and a justification too short or too long', () => {
    // Production 06 · case 02
    expect(messages({ kind: 'loss', category: null, justification: 'Molho queimou no fundo' })).toEqual({
      category: 'Escolha o motivo da perda.',
    })
    expect(messages({ kind: 'unused', category: null, justification: '   curta   ' })).toEqual({
      justification: 'Escreva ao menos 10 caracteres.',
    })
    expect(messages({ kind: 'unused', category: null, justification: 'x'.repeat(401) })).toEqual({
      justification: 'Use no máximo 400 caracteres.',
    })
    expect(messages({ kind: 'loss', category: 'spoiled', justification: 'Molho azedou na geladeira' })).toEqual({})
  })

  it('takes only the five causes of the count series (Production 21)', () => {
    for (const category of ['spoiled', 'dropped', 'contamination', 'prep_error', 'other'] as const) {
      expect(messages({ kind: 'loss', category, justification: 'Perdeu na cozinha hoje' })).toEqual({})
    }
    expect(messages({ kind: 'loss', category: 'burn' as never, justification: 'Molho queimou no fundo' })).toHaveProperty('category')
  })

  it('takes a real yield above zero with up to 3 places', () => {
    expect(completeFormSchema.safeParse({ actualQuantity: '12.5' }).success).toBe(true)
    expect(completeFormSchema.safeParse({ actualQuantity: '0' }).success).toBe(false)
    expect(completeFormSchema.safeParse({}).success).toBe(false)
  })
})
