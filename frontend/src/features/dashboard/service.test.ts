import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { z } from 'zod'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { CONTEXT_8_CYCLES } from './fixtures'
import { dashboardService } from './service'

describe('dashboardService', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('reads the context and returns its data, validated', async () => {
    // Dashboard 07 §12, case 5
    mock.onGet('/dashboard/context').reply(200, { success: true, data: CONTEXT_8_CYCLES })

    await expect(dashboardService.getContext()).resolves.toEqual(CONTEXT_8_CYCLES)
  })

  it('calls the section route and drops the filters without value', async () => {
    mock.onGet('/dashboard/financial', { params: { cmv_cycle: 'uuid-1' } }).reply(200, { success: true, data: { ok: true } })

    const result = await dashboardService.getSection('financial', { cmv_cycle: 'uuid-1', losses_cycle: undefined }, z.object({ ok: z.boolean() }))

    expect(result).toEqual({ ok: true })
    expect(mock.history.get[0].params).toEqual({ cmv_cycle: 'uuid-1' })
  })

  it('refuses a section answer that does not match its schema', async () => {
    mock.onGet('/dashboard/stock').reply(200, { success: true, data: { wrong: 1 } })

    await expect(dashboardService.getSection('stock', {}, z.object({ ok: z.boolean() }))).rejects.toThrow()
  })
})
