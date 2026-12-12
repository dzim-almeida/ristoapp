import { describe, expect, it } from 'vitest'

import {
  resetCodeFormSchema,
  resetDoneSchema,
  resetEmailFormSchema,
  resetPasswordFormSchema,
  resetRequestedSchema,
  resetStepSchema,
} from './password-reset.schema'

function messages(schema: { safeParse: (value: unknown) => { success: boolean; error?: { issues: { message: string; path: PropertyKey[] }[] } } }, value: unknown) {
  const result = schema.safeParse(value)
  return result.success ? [] : result.error!.issues.map((issue) => issue.message)
}

describe('password reset schemas', () => {
  it('accepts the request response', () => {
    // Auth 21 · case 01
    expect(resetRequestedSchema.safeParse({ expires_in: 900 }).success).toBe(true)
    expect(resetDoneSchema.safeParse({ email: 'helena@seurestaurante.com' }).success).toBe(true)
  })

  it('refuses a step response without a token or with an absurd lifetime', () => {
    // Auth 21 · case 02
    expect(resetStepSchema.safeParse({ expires_in: 600 }).success).toBe(false)
    expect(resetStepSchema.safeParse({ challenge_token: 'eyJ', expires_in: 86400 }).success).toBe(false)
    expect(resetStepSchema.safeParse({ challenge_token: 'eyJ', expires_in: 600 }).success).toBe(true)
  })

  it('trims the e-mail of step 1', () => {
    // Auth 21 · case 03
    expect(resetEmailFormSchema.parse({ email: ' helena@seurestaurante.com ' })).toEqual({ email: 'helena@seurestaurante.com' })
  })

  it('asks only for the e-mail when it is empty', () => {
    // Auth 21 · case 04
    expect(messages(resetEmailFormSchema, { email: '' })).toEqual(['Informe seu e-mail.'])
  })

  it('accepts a code of six digits', () => {
    // Auth 21 · case 05
    expect(resetCodeFormSchema.safeParse({ code: '482913' }).success).toBe(true)
  })

  it('asks only for the code when it is empty', () => {
    // Auth 21 · case 06
    expect(messages(resetCodeFormSchema, { code: '' })).toEqual(['Informe o código.'])
  })

  it.each(['48291', '48291a', '4829133'])('refuses the code "%s"', (code) => {
    // Auth 21 · case 07
    expect(messages(resetCodeFormSchema, { code })).toEqual(['O código tem 6 números.'])
  })

  it('flags a confirmation that differs in step 3', () => {
    // Auth 21 · case 08
    expect(messages(resetPasswordFormSchema, { newPassword: 'Nova@2027x', confirmPassword: 'Outra@2027x' })).toEqual([
      'As senhas não conferem.',
    ])
    expect(resetPasswordFormSchema.safeParse({ newPassword: 'Nova@2027x', confirmPassword: 'Nova@2027x' }).success).toBe(true)
  })
})
