import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { dashboardService } from './service'
import { MEAT_ITEMS, NOVEMBER_CHART, NOVEMBER_CMV, NOVEMBER_PERIODS, NOVEMBER_PURCHASES } from './test-support/fixtures'

const NOVEMBER = { period: 'month', month: '2026-11' } as const
const PAGE = { page: 2, pageSize: 20 }
const META = { page: 2, page_size: 20, total_items: 0, total_pages: 0 }

describe('dashboardService', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })
  afterEach(() => mock.restore())

  // Dashboard 07 · case 07
  it.each([
    ['/dashboard/periods', dashboardService.getPeriods, NOVEMBER_PERIODS],
    ['/dashboard/cmv', dashboardService.getCmv, NOVEMBER_CMV],
    ['/dashboard/dishes/chart', dashboardService.getDishChart, NOVEMBER_CHART],
    ['/dashboard/purchases', dashboardService.getPurchases, NOVEMBER_PURCHASES],
  ] as const)('reads %s with the period, or without any', async (url, call, answer) => {
    mock.onGet(url).reply(200, { success: true, data: answer })

    expect(await call(NOVEMBER)).toEqual(answer)
    await call(null)

    expect(mock.history.get.map((request) => request.params)).toEqual([{ period: 'month', month: '2026-11' }, {}])
  })

  it.each([
    [
      '/dashboard/dishes',
      () => dashboardService.getDishes(null, { ...PAGE, search: ' filé ', outOfChart: true, sort: '-sold' }),
      { search: 'filé', out_of_chart: true, sort: '-sold', page: 2, page_size: 20 },
    ],
    [
      '/dashboard/prices',
      () => dashboardService.getPrices(NOVEMBER, { ...PAGE, search: '', direction: 'up', sort: 'name' }),
      { period: 'month', month: '2026-11', direction: 'up', sort: 'name', page: 2, page_size: 20 },
    ],
    ['/dashboard/suppliers', () => dashboardService.getSuppliers(null, PAGE), { page: 2, page_size: 20 }],
  ])('sends only the filters in use to %s', async (url, call, params) => {
    mock.onGet(url).reply(200, { success: true, data: [], meta: META })

    expect(await call()).toEqual({ data: [], meta: META })
    expect(mock.history.get[0]!.params).toEqual(params)
  })

  it('asks the items of a group', async () => {
    // case 08
    mock.onGet('/dashboard/items').reply(200, { success: true, ...MEAT_ITEMS })

    expect(await dashboardService.getItems(NOVEMBER, { groupId: 'group-1', page: 1, pageSize: 5 })).toEqual(MEAT_ITEMS)
    expect(mock.history.get[0]!.params).toEqual({ period: 'month', month: '2026-11', group_id: 'group-1', page: 1, page_size: 5 })
  })

  it('refuses an answer out of the contract', async () => {
    mock.onGet('/dashboard/cmv').reply(200, { success: true, data: {} })
    await expect(dashboardService.getCmv(null)).rejects.toThrow()
  })
})
