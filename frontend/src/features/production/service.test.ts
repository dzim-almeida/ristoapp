import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { productionService } from './service'

const mock = new MockAdapter(http)

const SAUCE = '5564f4cf-7c4f-447f-95fe-1682dd30f730'
const BROTH = 'd0d84541-016b-4e5f-b966-cde7f8b82fe7'
const EMPTY = '69c712ea-e318-4720-b808-b5cbb26e8aa5'

const listRow = (id: string, name: string, stock: string) => ({ id, name, unit: 'kg', stock })
const meta = { page: 1, page_size: 50, total_items: 3, total_pages: 1 }

beforeEach(() => {
  configureSession({
    getAccessToken: () => null,
    refreshSession: () => Promise.reject(new Error('no refresh in these tests')),
    onSessionExpired: () => {},
  })
})

afterEach(() => {
  mock.reset()
})

describe('productionService.searchUnlottedItems', () => {
  it('reads the "Sem lote" balance in the detail of each semi-prepared item with stock', async () => {
    // Final verification V11: the list of items does not carry unlotted_quantity
    mock.onGet('/inventory/items').reply(200, {
      success: true,
      data: [listRow(SAUCE, 'Molho de tomate', '2.000'), listRow(BROTH, 'Caldo', '1.000'), listRow(EMPTY, 'Vazio', '0.000')],
      meta,
    })
    mock.onGet(`/inventory/items/${SAUCE}`).reply(200, { success: true, data: { ...listRow(SAUCE, 'Molho de tomate', '2.000'), unlotted_quantity: '2.000', unlotted_stored_quantity: '2.000' } })
    mock.onGet(`/inventory/items/${BROTH}`).reply(200, { success: true, data: { ...listRow(BROTH, 'Caldo', '1.000'), unlotted_quantity: '1.000', unlotted_stored_quantity: '0.000' } })

    const items = await productionService.searchUnlottedItems('')

    expect(mock.history.get[0]!.params).toEqual({ kind: 'semi_prepared', status: 'active', page: 1, page_size: 50 })
    // The item without stock is not read; the one whose "Sem lote" is all separated is left out (Production 12)
    expect(mock.history.get.map((request) => request.url)).not.toContain(`/inventory/items/${EMPTY}`)
    expect(items).toEqual([{ id: SAUCE, name: 'Molho de tomate', unit: 'kg', unlotted_stored_quantity: '2.000' }])
  })
})
