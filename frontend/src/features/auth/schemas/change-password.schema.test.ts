import { describe, expect, it } from 'vitest'

import { changePasswordFormSchema } from './change-password.schema'

function issues(values: Partial<Record<string, unknown>>) {
  const result = changePasswordFormSchema.safeParse({
    newPassword: 'MinhaSenha123',
    confirmPassword: 'MinhaSenha123',
    acceptTerms: true,
    ...values,
  })
  return result.success ? [] : result.error.issues.map((issue) => ({ path: issue.path.join('.'), message: issue.message }))
}

describe('changePasswordFormSchema', () => {
  it('accepts matching passwords of 8+ characters with the terms', () => {
    // case 06
    expect(issues({})).toEqual([])
  })

  it('says the passwords do not match on the confirmation', () => {
    // case 07
    expect(issues({ confirmPassword: 'OutraSenha123' })).toEqual([
      { path: 'confirmPassword', message: 'As senhas não conferem.' },
    ])
  })

  it('asks for the confirmation only once when it is empty', () => {
    // case 08
    expect(issues({ confirmPassword: '' })).toEqual([{ path: 'confirmPassword', message: 'Repita a nova senha.' }])
  })

  it.each([
    ['1234567', 'A senha precisa ter pelo menos 8 caracteres.'],
    ['        ', 'A senha não pode ser composta só de espaços.'],
  ])('uses the registration messages for %j', (password, message) => {
    // case 09
    expect(issues({ newPassword: password, confirmPassword: password })).toEqual([{ path: 'newPassword', message }])
  })

  it('requires the terms', () => {
    // case 10
    expect(issues({ acceptTerms: false })).toEqual([
      { path: 'acceptTerms', message: 'Para continuar, aceite os Termos de uso e a Política de privacidade.' },
    ])
  })
})
