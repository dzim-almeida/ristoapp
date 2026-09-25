import { describe, expect, it } from 'vitest'

import { authResponseSchema } from './session.schema'

const validResponse = {
  access_token: 'eyJhbGciOiJIUzI1NiJ9.payload.signature',
  token_type: 'bearer',
  user: {
    id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
    name: 'Carlos Almeida',
    email: 'operador@ristoapp.com',
  },
  company: {
    id: '7d9b6264-b522-4ef8-a28a-8141443f8c85',
    trade_name: 'RistoApp Matriz',
    role: 'admin',
  },
}

describe('authResponseSchema', () => {
  it('accepts a valid login response', () => {
    // case 23
    expect(authResponseSchema.parse(validResponse)).toEqual(validResponse)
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
