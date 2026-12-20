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

  it('writes a reading with no quantity (Inventory 41)', async () => {
    const use = labelUse()
    mock.onPost('/inventory/label-uses').reply((config) => {
      expect(JSON.parse(config.data)).toEqual({ lot_id: LOT_ID, portion_number: 4 })
      return [201, ok(use)]
    })

    expect((await inventoryService.useLabel({ lot_id: LOT_ID, portion_number: 4 })).id).toBe(use.id)
  })
})

describe('inventoryService: CMV option of the groups (Inventory 51)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  const GROUP = {
    id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
    name: 'Secos',
    is_system: false,
    counts_in_cmv: false,
    category_count: 1,
    item_count: 2,
    created_at: '2026-12-12T13:00:00Z',
    updated_at: '2026-12-12T13:00:00Z',
  }
  const META = { page: 1, page_size: 20, total_items: 1, total_pages: 1 }

  it.each([
    ['yes', { counts_in_cmv: true }],
    ['no', { counts_in_cmv: false }],
    ['all', {}],
  ] as const)('sends the CMV filter %s to the list', async (cmv, extra) => {
    // case 04
    let params: Record<string, unknown> = {}
    mock.onGet('/inventory/groups').reply((config) => {
      params = config.params
      return [200, { success: true, data: [GROUP], meta: META }]
    })

    await inventoryService.listGroups({ search: '', page: 1, cmv })

    expect(params).toEqual({ page: 1, page_size: 20, ...extra })
  })

  it('marks and unmarks a group with the PATCH of the CMV route', async () => {
    mock.onPatch(`/inventory/groups/${GROUP.id}/cmv`).reply((config) => {
      expect(JSON.parse(config.data)).toEqual({ counts_in_cmv: false })
      return [200, ok(GROUP)]
    })

    expect((await inventoryService.setGroupCmv(GROUP.id, false)).counts_in_cmv).toBe(false)
  })
})

describe('inventoryService: suppliers of the item (Inventory 56)', () => {
  let mock: MockAdapter
  const ITEM = 'b1f4c2d3-1a2b-4c3d-8e4f-5a6b7c8d9e0f'
  const SUPPLIER = '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b'
  const row = {
    price: '24.5000',
    price_updated_at: '2026-12-12T13:00:00Z',
    price_source: 'entry',
    supplier: { id: SUPPLIER, name: 'Hortifrúti São José', is_active: true },
    primary_vendor_name: 'Rafael Souza',
    unit: 'kg',
    linked_at: '2026-12-01T10:00:00Z',
  }

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('5: lists the suppliers of the item', async () => {
    mock.onGet(`/inventory/items/${ITEM}/suppliers`).reply(200, ok([row]))
    expect((await inventoryService.listItemSuppliers(ITEM))[0]?.supplier.name).toBe('Hortifrúti São José')
  })

  it('6: rejects a row that does not match the schema', async () => {
    mock.onGet(`/inventory/items/${ITEM}/suppliers`).reply(200, ok([{ ...row, supplier: { ...row.supplier, id: 'x' } }]))
    await expect(inventoryService.listItemSuppliers(ITEM)).rejects.toThrow()
  })

  it('7: searches only active suppliers and returns the data', async () => {
    mock.onGet('/inventory/suppliers', { params: { search: 'hort', status: 'active', page_size: 20 } }).reply(200, {
      success: true,
      data: [{ id: SUPPLIER, name: 'Hortifrúti São José', is_active: true, primary_vendor: { name: 'Rafael Souza' } }],
      meta: { page: 1, page_size: 20, total_items: 1, total_pages: 1 },
    })
    expect(await inventoryService.searchSuppliers('hort')).toHaveLength(1)
  })

  it('8 and 9: links with the price, or with null', async () => {
    const bodies: unknown[] = []
    mock.onPost(`/inventory/suppliers/${SUPPLIER}/items`).reply((config) => {
      bodies.push(JSON.parse(config.data))
      return [201, ok({})]
    })
    await inventoryService.linkSupplier(SUPPLIER, ITEM, '24.5000')
    await inventoryService.linkSupplier(SUPPLIER, ITEM, null)
    expect(bodies).toEqual([
      { item_id: ITEM, price: '24.5000' },
      { item_id: ITEM, price: null },
    ])
  })

  it('10: always sends the price key, null clears it', async () => {
    mock.onPatch(`/inventory/suppliers/${SUPPLIER}/items/${ITEM}`).reply((config) => {
      expect(JSON.parse(config.data)).toEqual({ price: null })
      return [200, ok({})]
    })
    await inventoryService.setSupplierPrice(SUPPLIER, ITEM, null)
  })

  it('11: unlinks with a DELETE answered by 204', async () => {
    mock.onDelete(`/inventory/suppliers/${SUPPLIER}/items/${ITEM}`).reply(204)
    await expect(inventoryService.unlinkSupplier(SUPPLIER, ITEM)).resolves.toBeUndefined()
  })

  it('12: encodes the ids in the path', async () => {
    mock.onDelete('/inventory/suppliers/a%2Fb/items/c%20d').reply(204)
    await expect(inventoryService.unlinkSupplier('a/b', 'c d')).resolves.toBeUndefined()
  })
})
