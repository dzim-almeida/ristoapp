import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { LOT_ID, labelInfo, labelUse, lotByCode, ok } from './label-reading.fixtures'
import { inventoryService } from './service'

describe('inventoryService: counts and label reading (Inventory 32)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('reads only the last complete count of the overview', async () => {
    mock.onGet('/stock-count/overview').reply(200, ok({ last_complete_count_at: '2026-11-25T12:00:00Z', other: 1 }))
    expect(await inventoryService.getCountOverview()).toEqual({ last_complete_count_at: '2026-11-25T12:00:00Z' })
  })

  it('reads a label by the lot and the portion number', async () => {
    mock.onGet('/inventory/labels/by-code', { params: { lot_id: LOT_ID, portion_number: 4 } }).reply(200, ok(labelInfo()))
    expect((await inventoryService.getLabel(LOT_ID, 4)).label_code).toBe('OP-2026-084-4')
  })

  it('reads a lot by its code', async () => {
    mock.onGet('/inventory/lots/by-code', { params: { code: 'OP-2026-084' } }).reply(200, ok(lotByCode()))
    expect((await inventoryService.getLotByCode('OP-2026-084')).portions).toHaveLength(4)
  })

  it('sends the justification of a lot discard (count decision 163)', async () => {
    mock.onPost(`/inventory/lots/${LOT_ID}/discard`).reply((config) => {
      expect(JSON.parse(config.data)).toEqual({ justification: 'Vencido sem uso na cozinha' })
      return [200, ok({ id: LOT_ID, code: 'OP-2026-071', produced_at: '2026-10-30T19:45:00Z', expires_at: '2026-10-31T13:00:00Z', status: 'depleted', conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C' }, balance: '0.000' })]
    })
    expect((await inventoryService.discardLot(LOT_ID, 'Vencido sem uso na cozinha')).status).toBe('depleted')
  })

  it('writes a reading, a return and a leftover', async () => {
    const use = labelUse()
    mock.onPost('/inventory/label-uses').reply((config) => {
      expect(JSON.parse(config.data)).toEqual({ lot_id: LOT_ID, portion_number: 4 })
      return [201, ok(use)]
    })
    mock.onPost(`/inventory/label-uses/${use.id}/return`).reply(201, ok({ use, corrected_lot: null }))
    mock.onPost(`/inventory/label-uses/${use.id}/leftover`).reply((config) => {
      expect(JSON.parse(config.data)).toEqual({ quantity: '0.200' })
      return [201, ok({ use, portion: { id: LOT_ID, number: 11, label: 'Sobra da Porção 4', status: 'label_pending' } })]
    })

    expect((await inventoryService.useLabel({ lot_id: LOT_ID, portion_number: 4 })).id).toBe(use.id)
    expect((await inventoryService.returnLabel(use.id, {})).corrected_lot).toBeNull()
    expect((await inventoryService.labelLeftover(use.id, { quantity: '0.200' })).portion.number).toBe(11)
  })
})
