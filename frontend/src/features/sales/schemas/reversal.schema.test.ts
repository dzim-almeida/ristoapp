import { describe, expect, it } from 'vitest'

import { reversalSchema } from './reversal.schema'

const reasonError = (reason: string) => {
  const result = reversalSchema.safeParse({ reason })
  return result.success ? null : result.error.issues[0]?.message
}

describe('reversalSchema', () => {
  it('takes only a justification of 10 to 400 characters, trimmed', () => {
    // Sales 21 · case 3
    expect(reasonError('a'.repeat(9))).toBe('Escreva ao menos 10 caracteres.')
    expect(reasonError('     ')).toBe('Escreva ao menos 10 caracteres.')
    expect(reasonError('a'.repeat(10))).toBeNull()
    expect(reasonError('a'.repeat(400))).toBeNull()
    expect(reasonError('a'.repeat(401))).toBe('A justificativa pode ter no máximo 400 caracteres.')
    expect(reversalSchema.parse({ reason: '  Arquivo errado do caixa  ' })).toEqual({ reason: 'Arquivo errado do caixa' })
    expect(Object.keys(reversalSchema.shape)).toEqual(['reason'])
  })
})
