import { describe, expect, it } from 'vitest'

import { authResponseSchema, loginResponseSchema } from './session.schema'

const validResponse = {
  access_token: 'eyJhbGciOiJIUzI1NiJ9.payload.signature',
  token_type: 'bearer',
  user: {
    id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
    name: 'Helena Martins',
    email: 'operador@ristoapp.com',
  },
  company: {
    id: '7d9b6264-b522-4ef8-a28a-8141443f8c85',
    trade_name: 'RistoApp Matriz',
    role: 'admin',
    is_owner: false,
  },
}

describe('authResponseSchema', () => {
  it('accepts a valid login response', () => {
    // case 23
    expect(authResponseSchema.parse(validResponse)).toEqual(validResponse)
  })

  it('accepts is_owner', () => {
    // Team 07, case 01
    const response = { ...validResponse, company: { ...validResponse.company, is_owner: true } }

    expect(authResponseSchema.parse(response).company.is_owner).toBe(true)
  })

  it('reads a response without is_owner as false', () => {
    // Team 07, case 02: new frontend with the old backend must not drop the sessions
    const { is_owner: _omitted, ...company } = validResponse.company

    expect(authResponseSchema.parse({ ...validResponse, company }).company.is_owner).toBe(false)
  })

  it('drops unknown fields', () => {
    // case 24
    const parsed = authResponseSchema.parse({
      ...validResponse,
      user: { ...validResponse.user, phone: '11987654321' },
    })

    expect(parsed.user).not.toHaveProperty('phone')
  })

  it('accepts an e-mail the zod e-mail validator could refuse', () => {
    // case 27
    const response = { ...validResponse, user: { ...validResponse.user, email: 'joão@restaurante.com.br' } }

    expect(authResponseSchema.safeParse(response).success).toBe(true)
  })

  it.each([
    ['case 25: unknown role', { company: { ...validResponse.company, role: 'manager' } }],
    ['case 26: user id is not a UUID', { user: { ...validResponse.user, id: '42' } }],
    ['case 28: missing access_token', { access_token: undefined }],
    ['wrong token type', { token_type: 'mac' }],
  ])('rejects %s', (_name, override) => {
    expect(authResponseSchema.safeParse({ ...validResponse, ...override }).success).toBe(false)
  })
})

describe('loginResponseSchema (Spec 15)', () => {
  it('accepts the session step', () => {
    // case 01
    const parsed = loginResponseSchema.parse({ next_step: 'session', ...validResponse })

    expect(parsed.next_step).toBe('session')
  })

  it('accepts the change_password step', () => {
    // case 02
    const parsed = loginResponseSchema.parse({ next_step: 'change_password', challenge_token: 'tok', expires_in: 600 })

    expect(parsed).toEqual({ next_step: 'change_password', challenge_token: 'tok', expires_in: 600 })
  })

  it.each([
    ['without challenge_token (case 03)', { next_step: 'change_password', expires_in: 600 }],
    ['with a day of validity (case 04)', { next_step: 'change_password', challenge_token: 'tok', expires_in: 86400 }],
    ['in the old format, without next_step (case 05)', validResponse],
  ])('refuses a response %s', (_, body) => {
    expect(loginResponseSchema.safeParse(body).success).toBe(false)
  })
})
