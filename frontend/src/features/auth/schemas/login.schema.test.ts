import { describe, expect, it } from 'vitest'

import { loginFormSchema, readLoginPrefill } from './login.schema'

function errorsOf(values: Partial<Record<string, unknown>>) {
  const result = loginFormSchema.safeParse({ email: 'a@b.com', password: 'x', rememberMe: false, ...values })
  return result.success ? [] : result.error.issues.map((issue) => issue.message)
}

describe('loginFormSchema', () => {
  it('accepts e-mail and password', () => {
    // case 01
    expect(errorsOf({})).toEqual([])
  })

  it('trims the e-mail', () => {
    // case 02
    const parsed = loginFormSchema.parse({ email: '  a@b.com  ', password: 'x', rememberMe: false })

    expect(parsed.email).toBe('a@b.com')
  })

  it.each([
    ['case 03: empty e-mail', { email: '' }, 'Informe seu e-mail.'],
    ['case 04: e-mail without @', { email: 'carlos' }, 'Informe um e-mail válido.'],
    ['case 06: empty password', { password: '' }, 'Informe sua senha.'],
    ['case 08: password over 128', { password: 'x'.repeat(129) }, 'A senha pode ter no máximo 128 caracteres.'],
  ])('rejects %s', (_name, values, message) => {
    expect(errorsOf(values)).toEqual([message])
  })

  it.each([
    ['case 05: accented e-mail', { email: 'joão@restaurante.com.br' }],
    ['case 07: 3-character password (no minimum on login)', { password: 'abc' }],
  ])('accepts %s', (_name, values) => {
    expect(errorsOf(values)).toEqual([])
  })
})

describe('readLoginPrefill (Spec 12 §9.2, Spec 15 §7.3)', () => {
  it('reads a valid e-mail from the history state', () => {
    expect(readLoginPrefill({ email: ' carlos@restaurante.com ', back: '/cadastro' })).toEqual({
      email: 'carlos@restaurante.com',
      notice: null,
      noticeTone: 'neutral',
    })
  })

  it.each([null, undefined, 'texto', { email: 'carlos' }, { email: 42 }, {}])(
    'ignores %j',
    (state) => {
      expect(readLoginPrefill(state)).toEqual({ email: null, notice: null, noticeTone: 'neutral' })
    },
  )

  it('reads the e-mail and the notice', () => {
    // case 11
    expect(readLoginPrefill({ email: 'a@b.com', notice: 'Texto' })).toEqual({ email: 'a@b.com', notice: 'Texto', noticeTone: 'neutral' })
  })

  it('drops an invalid notice and keeps the e-mail', () => {
    // case 12
    expect(readLoginPrefill({ email: 'a@b.com', notice: 'x'.repeat(301) })).toEqual({ email: 'a@b.com', notice: null, noticeTone: 'neutral' })
  })

  it('reads the success tone of the notice', () => {
    // Auth 21 · case 09
    expect(readLoginPrefill({ email: 'a@b.com', notice: 'Senha redefinida.', noticeTone: 'success' })).toEqual({
      email: 'a@b.com',
      notice: 'Senha redefinida.',
      noticeTone: 'success',
    })
  })

  it('falls back to the neutral tone when it is absent or unknown', () => {
    // Auth 21 · case 10
    expect(readLoginPrefill({ email: 'a@b.com', notice: 'Texto' }).noticeTone).toBe('neutral')
    expect(readLoginPrefill({ email: 'a@b.com', notice: 'Texto', noticeTone: 'x' })).toEqual({
      email: 'a@b.com',
      notice: 'Texto',
      noticeTone: 'neutral',
    })
  })
})
