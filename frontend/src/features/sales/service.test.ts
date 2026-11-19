import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { postingsPage, POSTINGS } from './fixtures'
import { salesService, toListParams } from './service'

describe('salesService', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('sends the filters of the history as the API names them', async () => {
    // Sales 10 · case 05
    const query = { search: 'VD', status: 'reversed' as const, source: 'manual' as const, confirmedFrom: '2026-11-01T00:00:00.000Z', page: 2 }
    mock.onGet('/sales/postings').reply(200, { success: true, ...postingsPage(POSTINGS) })

    const page = await salesService.listPostings(query)

    expect(mock.history.get[0]!.params).toEqual({
      status: 'reversed',
      source: 'manual',
      search: 'VD',
      confirmed_from: '2026-11-01T00:00:00.000Z',
      page: 2,
      page_size: 20,
    })
    expect(page.data).toHaveLength(5)
    expect(toListParams({ search: '', status: null, source: null, confirmedFrom: null, page: 1 })).toEqual({ page: 1, page_size: 20 })
  })

  it('reads the status and saves the rhythm', async () => {
    mock.onGet('/sales/status').reply(200, {
      success: true,
      data: { posted_until: null, last_confirmed_at: null, rhythm: 'weekly', today: '2026-11-19', days_behind: null, overdue: false },
    })
    mock.onPatch('/sales/settings').reply(200, { success: true, data: { rhythm: 'monthly' } })

    expect((await salesService.getStatus()).posted_until).toBeNull()
    expect(await salesService.updateSettings('monthly')).toEqual({ rhythm: 'monthly' })
    expect(JSON.parse(mock.history.patch[0]!.data)).toEqual({ rhythm: 'monthly' })
  })
})
