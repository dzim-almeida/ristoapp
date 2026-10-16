import { describe, expect, it } from 'vitest'

import { reversalFormSchema } from './reversal-form.schema'

const reasonError = (reason: string) => {
  const result = reversalFormSchema.safeParse({ reason, password: 'Senha@2026' })
  return result.success ? null : result.error.issues[0]!.message
}

describe('reversalFormSchema', () => {
  it('asks for 10 to 500 characters of justification', () => {
    // Transactions 07 · case 01
    expect(reasonError('123456789')).toBe('A justificativa precisa de pelo menos 10 caracteres.')
    expect(reasonError('          ')).toBe('A justificativa precisa de pelo menos 10 caracteres.')
    expect(reasonError('x'.repeat(501))).toBe('A justificativa pode ter até 500 caracteres.')
    expect(reversalFormSchema.safeParse({ reason: 'Preço digitado errado.', password: '' }).error?.issues[0]?.message).toBe(
      'Informe sua senha.',
    )
  })

  it('trims the justification and keeps the password as typed', () => {
    // Transactions 07 · case 02
    expect(reversalFormSchema.parse({ reason: '  Preço digitado errado.  ', password: ' Senha@2026 ' })).toEqual({
      reason: 'Preço digitado errado.',
      password: ' Senha@2026 ',
    })
  })
})
