import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { EXECUTIONS, GROUP_OPTIONS, OVERVIEW, RESPONSIBLES, ROUTINES, page } from './fixtures'
import { stockCountService } from './service'

const GROUP = GROUP_OPTIONS[0]!.id
const PERSON = RESPONSIBLES[0]!.id

describe('stockCountService', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('sends the filters of the routines as the API names them', async () => {
    // Stock-Count 07 · case 09
    mock.onGet('/stock-count/routines').reply(200, { success: true, ...page(ROUTINES) })

    const result = await stockCountService.listRoutines({
      search: ' carnes ',
      groupId: GROUP,
      frequency: 'weekly',
      responsibleId: PERSON,
      situation: 'paused',
      page: 2,
    })

    expect(mock.history.get[0]!.params).toEqual({
      search: 'carnes',
      group_id: GROUP,
      frequency: 'weekly',
      responsible_id: PERSON,
      status: 'paused',
      page: 2,
      page_size: 20,
    })
    expect(result.data).toHaveLength(5)
  })

  it('asks the active routines for the situations of an open execution', async () => {
    // D5: "em andamento", "aguardando" and "programada" are derived from the active routines
    mock.onGet('/stock-count/routines').reply(200, { success: true, ...page([]) })

    await stockCountService.listRoutines({ search: '', groupId: null, frequency: null, responsibleId: null, situation: 'in_progress', page: 1 })
    await stockCountService.listRoutines({ search: '', groupId: null, frequency: null, responsibleId: null, situation: null, page: 1 }, 1)

    expect(mock.history.get[0]!.params).toEqual({ status: 'active', page: 1, page_size: 20 })
    expect(mock.history.get[1]!.params).toEqual({ page: 1, page_size: 1 })
  })

  it('sends the filters of the executions as the API names them', async () => {
    // Stock-Count 07 · case 09
    mock.onGet('/stock-count/executions').reply(200, { success: true, ...page(EXECUTIONS) })

    const result = await stockCountService.listExecutions({
      search: 'CT-0031',
      origin: 'correction',
      responsibleId: PERSON,
      status: 'completed',
      dateFrom: '2026-11-01',
      dateTo: '2026-11-24',
      page: 3,
    })

    expect(mock.history.get[0]!.params).toEqual({
      search: 'CT-0031',
      origin: 'correction',
      responsible_id: PERSON,
      status: 'completed',
      date_from: '2026-11-01',
      date_to: '2026-11-24',
      page: 3,
      page_size: 20,
    })
    expect(result.data).toHaveLength(6)
  })

  it('reads the overview and the options of the filters', async () => {
    mock.onGet('/stock-count/overview').reply(200, { success: true, data: OVERVIEW })
    mock.onGet('/stock-count/groups/options').reply(200, { success: true, data: GROUP_OPTIONS })
    mock.onGet('/stock-count/responsibles').reply(200, { success: true, data: RESPONSIBLES })

    expect(await stockCountService.getOverview()).toEqual(OVERVIEW)
    expect(await stockCountService.listGroupOptions()).toEqual(GROUP_OPTIONS)
    expect(await stockCountService.listResponsibles()).toEqual(RESPONSIBLES)
  })

  it('refuses an answer outside the contract', async () => {
    mock.onGet('/stock-count/overview').reply(200, { success: true, data: { ...OVERVIEW, in_progress: 'two' } })

    await expect(stockCountService.getOverview()).rejects.toThrow()
  })
})
