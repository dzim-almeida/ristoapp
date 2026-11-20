import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { inventoryService } from './service'

describe('inventoryService.getSalesStatus', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('reads GET /sales/status and validates it', async () => {
    // Inventory 26 · case 02
    mock.onGet('/sales/status').reply(200, {
      success: true,
      data: { posted_until: '2026-11-09', last_confirmed_at: null, rhythm: 'weekly', today: '2026-11-18', days_behind: 9, overdue: true },
    })
    expect(await inventoryService.getSalesStatus()).toMatchObject({ posted_until: '2026-11-09', overdue: true })

    mock.onGet('/sales/status').reply(200, { success: true, data: { posted_until: 'ontem' } })
    await expect(inventoryService.getSalesStatus()).rejects.toThrow()
  })
})
