import { describe, expect, it } from 'vitest'

import { ownPasswordFormSchema } from './own-password.schema'

const valid = { currentPassword: 'Senha@2026', newPassword: 'NovaSenha@2027', confirmPassword: 'NovaSenha@2027' }

function messages(values: Partial<typeof valid>): Record<string, string[]> {
  const result = ownPasswordFormSchema.safeParse({ ...valid, ...values })
  if (result.success) return {}
  const byField: Record<string, string[]> = {}
  for (const issue of result.error.issues) (byField[String(issue.path[0])] ??= []).push(issue.message)
  return byField
}

describe('ownPasswordFormSchema', () => {
  it('accepts a current password, a new one different from it and a matching confirmation', () => {
    // Auth 20 · case 01
    expect(ownPasswordFormSchema.safeParse(valid).success).toBe(true)
  })

  it('requires the current password', () => {
    // Auth 20 · case 02
    expect(messages({ currentPassword: '' }).currentPassword).toEqual(['Informe sua senha atual.'])
  })

  it('limits the current password to 128 characters', () => {
    // Auth 20 · case 03
    expect(messages({ currentPassword: 'a'.repeat(129) }).currentPassword).toEqual([
      'A senha pode ter no máximo 128 caracteres.',
    ])
  })

  it('does not apply the creation rule to the current password', () => {
    // Auth 20 · case 04
    expect(ownPasswordFormSchema.safeParse({ ...valid, currentPassword: 'abc' }).success).toBe(true)
  })

  it('applies the new password rule', () => {
    // Auth 20 · case 05
    expect(messages({ newPassword: 'Abc@123', confirmPassword: 'Abc@123' }).newPassword).toEqual([
      'A senha precisa ter pelo menos 8 caracteres.',
    ])
    expect(messages({ newPassword: '        ', confirmPassword: '        ' }).newPassword).toEqual([
      'A senha não pode ser composta só de espaços.',
    ])
  })

  it('flags a confirmation that differs', () => {
    // Auth 20 · case 06
    expect(messages({ confirmPassword: 'OutraSenha@2027' }).confirmPassword).toEqual(['As senhas não conferem.'])
  })

  it('only asks to repeat the password when the confirmation is empty', () => {
    // Auth 20 · case 07
    expect(messages({ confirmPassword: '' }).confirmPassword).toEqual(['Repita a nova senha.'])
  })

  it('refuses a new password equal to the current one', () => {
    // Auth 20 · case 08
    expect(messages({ newPassword: valid.currentPassword, confirmPassword: valid.currentPassword }).newPassword).toEqual([
      'A nova senha precisa ser diferente da senha atual.',
    ])
  })
})
