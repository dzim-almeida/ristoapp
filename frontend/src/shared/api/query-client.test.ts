import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { describe, expect, it } from 'vitest'
import { z } from 'zod'

import { queryClient } from './query-client'

type RetryFn = (failureCount: number, error: unknown) => boolean

const retry = queryClient.getDefaultOptions().queries?.retry as RetryFn

function httpError(status: number): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const response = { status, data: '', statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, {}, response)
}

const networkError = new AxiosError('Network Error', 'ERR_NETWORK', { headers: new AxiosHeaders() })
const zodError = z.string().safeParse(1).error

describe('queryClient retry policy', () => {
  it.each([
    ['case 20: network error', networkError],
    ['case 21: 503', httpError(503)],
  ])('retries %s up to 2 times', (_name, error) => {
    expect(retry(0, error)).toBe(true)
    expect(retry(1, error)).toBe(true)
    expect(retry(2, error)).toBe(false)
  })

  it.each([
    ['404', httpError(404)],
    ['INVALID_RESPONSE', zodError],
  ])('does not retry %s (case 22)', (_name, error) => {
    expect(retry(0, error)).toBe(false)
  })

  it('never retries mutations', () => {
    expect(queryClient.getDefaultOptions().mutations?.retry).toBe(false)
  })
})
