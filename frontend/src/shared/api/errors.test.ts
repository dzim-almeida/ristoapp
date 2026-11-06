import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { describe, expect, it } from 'vitest'
import { z } from 'zod'

import { ApiError, readErrorCode, toApiError } from './errors'

function axiosError(status: number, data: unknown): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, {}, response)
}

function errorBody(error: Record<string, unknown>) {
  return { success: false, error: { field: null, details: [], ...error } }
}

describe('toApiError', () => {
  it('reads the code and field of an application error', () => {
    // case 12
    const error = axiosError(
      409,
      errorBody({
        code: 'EMAIL_ALREADY_REGISTERED',
        message: 'Este e-mail já está cadastrado.',
        field: 'email',
      }),
    )

    const result = toApiError(error)

    expect(result).toBeInstanceOf(ApiError)
    expect(result.status).toBe(409)
    expect(result.code).toBe('EMAIL_ALREADY_REGISTERED')
    expect(result.message).toBe('Este e-mail já está cadastrado.')
    expect(result.fields).toEqual({ email: 'Este e-mail já está cadastrado.' })
  })

  it('builds field errors from the details of a validation error', () => {
    // case 13
    const error = axiosError(
      422,
      errorBody({
        code: 'VALIDATION_ERROR',
        message: 'Verifique os campos destacados.',
        details: [
          { field: 'cnpj', message: 'CNPJ inválido.' },
          { field: 'cnpj', message: 'Second message for the same field.' },
          { field: null, message: 'Corpo inválido.' },
        ],
      }),
    )

    const result = toApiError(error)

    expect(result.code).toBe('VALIDATION_ERROR')
    expect(result.fields).toEqual({ cnpj: 'CNPJ inválido.' })
  })

  it('keeps every detail in order, for screens that list them', () => {
    // Tech-spec 11 §10: the recipes above a lower ceiling (SHELF_LIFE_CEILING_BELOW_RECIPES)
    const details = [
      { field: 'max_shelf_life', message: 'Molho de Tomate Base: 5 dias' },
      { field: 'max_shelf_life', message: 'Fundo de Legumes: 4 dias' },
      { field: null, message: 'Sem campo' },
    ]
    const error = axiosError(409, errorBody({ code: 'SHELF_LIFE_CEILING_BELOW_RECIPES', message: '2 fichas.', details }))

    expect(toApiError(error).details).toEqual(details)
    expect(new ApiError(400, 'X', 'x').details).toEqual([])
  })

  it('returns UNKNOWN when the error body is outside the contract', () => {
    // case 14
    const result = toApiError(axiosError(409, errorBody({ code: 123, message: 'x' })))

    expect(result.code).toBe('UNKNOWN')
    expect(result.status).toBe(409)
  })

  it('returns NETWORK_ERROR when there is no response', () => {
    // case 15
    const error = new AxiosError('Network Error', 'ERR_NETWORK', { headers: new AxiosHeaders() })

    expect(toApiError(error).code).toBe('NETWORK_ERROR')
    expect(toApiError(error).status).toBe(0)
  })

  it('returns UNKNOWN for an HTML error page', () => {
    // case 16
    const result = toApiError(axiosError(500, '<html>Bad gateway</html>'))

    expect(result.code).toBe('UNKNOWN')
    expect(result.status).toBe(500)
  })

  it('returns INVALID_RESPONSE for a ZodError', () => {
    // case 17
    const zodError = z.object({ id: z.string() }).safeParse({}).error

    const result = toApiError(zodError)

    expect(result.code).toBe('INVALID_RESPONSE')
    expect(result.status).toBe(0)
  })

  it('returns UNKNOWN for any other error', () => {
    // case 18
    const result = toApiError(new TypeError('boom'))

    expect(result.code).toBe('UNKNOWN')
    expect(result.status).toBe(0)
  })

  it('returns an ApiError unchanged', () => {
    const error = new ApiError(403, 'FORBIDDEN_ROLE', 'Sem permissão.')

    expect(toApiError(error)).toBe(error)
  })
})

describe('readErrorCode', () => {
  it('returns the code of a valid body and null otherwise', () => {
    // case 19
    expect(readErrorCode(errorBody({ code: 'ACCESS_TOKEN_INVALID', message: 'x' }))).toBe(
      'ACCESS_TOKEN_INVALID',
    )
    expect(readErrorCode('<html></html>')).toBeNull()
    expect(readErrorCode({ detail: { code: 'ACCESS_TOKEN_INVALID' } })).toBeNull()
  })
})
