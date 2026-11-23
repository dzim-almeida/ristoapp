import { describe, expect, it } from 'vitest'

import { reversalSchema } from './reversal.schema'

const reasonError = (reason: string) => {
  const result = reversalSchema.safeParse({ reason, password: 'segredo' })
  return result.success ? null : result.error.issues[0]?.message
}

describe('reversalSchema', () => {
  it('takes a justification of 10 to 400 characters and keeps the password as typed', () => {
    // Sales 15 · case 02
    expect(reasonError('a'.repeat(9))).toBe('A justificativa deve ter pelo menos 10 caracteres.')
    expect(reasonError('a'.repeat(10))).toBeNull()
    expect(reasonError('a'.repeat(400))).toBeNull()
    expect(reasonError('a'.repeat(401))).toBe('A justificativa pode ter no máximo 400 caracteres.')
    expect(reasonError('     ')).toBe('Informe a justificativa.')
    expect(reversalSchema.parse({ reason: '  Arquivo errado do caixa  ', password: ' senha com espaço ' })).toEqual({
      reason: 'Arquivo errado do caixa',
      password: ' senha com espaço ',
    })
    const empty = reversalSchema.safeParse({ reason: 'a'.repeat(20), password: '' })
    expect(empty.success ? null : empty.error.issues[0]?.message).toBe('Informe a sua senha.')
  })
})
