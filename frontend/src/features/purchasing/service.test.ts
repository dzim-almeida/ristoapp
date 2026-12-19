import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import {
  closedPurchase,
  item,
  itemSupplier,
  FLOUR_REF,
  LIST_ID,
  option,
  placedPurchase,
  priceAnalysis,
  purchase,
  purchaseListDetail,
  purchaseListRow,
  recommendations,
} from './purchase.fixtures'
import { purchaseService, supplierService } from './service'

const NO_PERIOD = { preset: 'todo', start: null, end: null } as const

const ENTRY = {
  id: '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Distribuidora Alvorada',
  is_active: true,
  primary_vendor: { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f60', name: 'Mariana Souza', phone: '11987654321', is_primary: true },
  vendor_count: 2,
  item_count: 4,
  updated_at: '2026-12-15T14:03:11.204Z',
}

function page(data: unknown[]) {
  return { success: true, data, meta: { page: 1, page_size: 20, total_items: data.length, total_pages: 1 } }
}

describe('supplierService.listSuppliers (Purchasing 01 §8.2)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('sends page and page_size, and neither search nor status when they are empty', async () => {
    // case 6
    mock.onGet('/inventory/suppliers').reply((config) => {
      expect(config.params).toEqual({ page: 2, page_size: 20 })
      return [200, page([ENTRY])]
    })

    const result = await supplierService.listSuppliers({ search: '', status: 'all', page: 2 })

    expect(result.data[0]!.name).toBe('Distribuidora Alvorada')
  })

  it('sends search and status when they are filled', async () => {
    // case 7
    mock.onGet('/inventory/suppliers').reply((config) => {
      expect(config.params).toEqual({ page: 1, page_size: 20, search: 'alvorada', status: 'inactive' })
      return [200, page([])]
    })

    await supplierService.listSuppliers({ search: 'alvorada', status: 'inactive', page: 1 })
  })

  it('accepts a supplier without vendors', async () => {
    // case 8
    mock.onGet('/inventory/suppliers').reply(200, page([{ ...ENTRY, primary_vendor: null, vendor_count: 0 }]))

    const result = await supplierService.listSuppliers({ search: '', status: 'all', page: 1 })

    expect(result.data[0]!.primary_vendor).toBeNull()
  })

  it('throws when the response is outside the contract', async () => {
    // case 9
    const { vendor_count: _omitted, ...broken } = ENTRY
    mock.onGet('/inventory/suppliers').reply(200, page([broken]))

    await expect(supplierService.listSuppliers({ search: '', status: 'all', page: 1 })).rejects.toThrow()
  })
})

describe('supplierService.createSupplier (Purchasing 02 §8.2)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('posts the payload and returns the supplier of the response', async () => {
    const supplier = {
      id: ENTRY.id,
      name: 'Distribuidora Alvorada',
      description: null,
      is_active: true,
      vendors: [{ id: ENTRY.primary_vendor.id, name: 'Mariana Souza', phone: '11987654321', is_primary: true }],
      item_count: 0,
      created_at: ENTRY.updated_at,
      updated_at: ENTRY.updated_at,
    }
    mock.onPost('/inventory/suppliers').reply((config) => {
      expect(JSON.parse(config.data)).toEqual({
        name: 'Distribuidora Alvorada',
        vendors: [{ name: 'Mariana Souza', phone: '11987654321', is_primary: true }],
      })
      return [201, { success: true, data: supplier }]
    })

    const created = await supplierService.createSupplier({
      name: 'Distribuidora Alvorada',
      vendors: [{ name: 'Mariana Souza', phone: '11987654321', is_primary: true }],
    })

    expect(created.vendors).toHaveLength(1)
  })
})

describe('supplierService items and options (Purchasing 04 §8.2)', () => {
  let mock: MockAdapter
  const REF = {
    id: '3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
    name: 'Leite integral',
    sku: 'LT-014',
    category_name: 'Laticínios',
    unit: 'l',
    base_unit: 'ml',
    is_active: true,
  }
  const ROW = { item: REF, price: '24.5000', price_updated_at: '2026-12-12T15:00:00.000Z', price_source: 'entry', linked_at: '2026-09-03T10:00:00.000Z' }

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('lists the links with page and page_size 10, encoding the id', async () => {
    // case 15
    mock.onGet('/inventory/suppliers/a%2Fb/items').reply((config) => {
      expect(config.params).toEqual({ page: 2, page_size: 10 })
      return [200, page([ROW])]
    })

    const result = await supplierService.listSupplierItems('a/b', 2)

    expect(result.data[0]!.item.name).toBe('Leite integral')
  })

  it('searches the options with search and accepts is_linked and at_supplier_limit', async () => {
    // case 16
    mock.onGet('/inventory/suppliers/abc/item-options').reply((config) => {
      expect(config.params).toEqual({ search: 'leite' })
      return [200, { success: true, data: [{ item: REF, is_linked: true, at_supplier_limit: false }] }]
    })

    const options = await supplierService.listItemOptions('abc', 'leite')

    expect(options[0]).toMatchObject({ is_linked: true, at_supplier_limit: false })
  })

  it('accepts a link without a price and refuses an unknown origin', async () => {
    // case 17
    mock.onGet('/inventory/suppliers/abc/items').replyOnce(200, page([{ ...ROW, price: null, price_updated_at: null, price_source: null }]))
    await expect(supplierService.listSupplierItems('abc', 1)).resolves.toBeDefined()

    mock.onGet('/inventory/suppliers/abc/items').replyOnce(200, page([{ ...ROW, price_source: 'magic' }]))
    await expect(supplierService.listSupplierItems('abc', 1)).rejects.toThrow()
  })
})

const PURCHASE = {
  id: '3c2a1b0f-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  code: 'CP-0042',
  name: 'Compra da semana',
  status: 'placed',
  receiving: false,
  created_at: '2026-12-15T14:03:11.204Z',
  created_by_name: 'Marina Lopes',
  updated_at: '2026-12-15T14:03:11.204Z',
  placed_at: '2026-12-15T14:10:00.000Z',
  completed_at: null,
  cancelled_at: null,
  estimated_total: '95.80',
  items_count: 3,
  supplier_names: ['Alvorada'],
  suppliers_count: 1,
  source_list: null,
}

describe('purchaseService.listPurchases (Purchasing 05 §8.2)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('calls /purchasing/purchases with page and page_size, without status and search when empty', async () => {
    // case 6
    mock.onGet('/purchasing/purchases').reply(200, page([PURCHASE]))

    const result = await purchaseService.listPurchases({ tab: 'purchases', status: 'all', search: '', page: 1, period: NO_PERIOD, supplierId: null })

    expect(mock.history.get[0]?.params).toEqual({ page: 1, page_size: 20 })
    expect(result.data[0]?.code).toBe('CP-0042')
  })

  it('asks the drafts with status=draft and the search', async () => {
    // case 7
    mock.onGet('/purchasing/purchases').reply(200, page([]))

    await purchaseService.listPurchases({ tab: 'drafts', status: 'all', search: '42', page: 1, period: NO_PERIOD, supplierId: null })

    expect(mock.history.get[0]?.params).toEqual({ page: 1, page_size: 20, status: 'draft', search: '42' })
  })

  it('accepts a purchase without suppliers and dates, and refuses a bad code or a missing field', async () => {
    // case 8
    mock.onGet('/purchasing/purchases').replyOnce(200, page([{ ...PURCHASE, supplier_names: [], suppliers_count: 0, placed_at: null }]))
    await expect(purchaseService.listPurchases({ tab: 'purchases', status: 'all', search: '', page: 1, period: NO_PERIOD, supplierId: null })).resolves.toBeDefined()

    mock.onGet('/purchasing/purchases').replyOnce(200, page([{ ...PURCHASE, code: 'PD-0042' }]))
    await expect(purchaseService.listPurchases({ tab: 'purchases', status: 'all', search: '', page: 1, period: NO_PERIOD, supplierId: null })).rejects.toThrow()

    const { items_count: _omitted, ...incomplete } = PURCHASE
    mock.onGet('/purchasing/purchases').replyOnce(200, page([incomplete]))
    await expect(purchaseService.listPurchases({ tab: 'purchases', status: 'all', search: '', page: 1, period: NO_PERIOD, supplierId: null })).rejects.toThrow()
  })
})

describe('purchaseService, draft and detail (Purchasing 06 §8.2)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  const ok = (data: unknown) => ({ success: true, data })

  it('reads a draft with stock, last purchase, packages and category, and a placed purchase with them null', async () => {
    // case 10
    mock.onGet(`/purchasing/purchases/${purchase().id}`).replyOnce(200, ok(purchase()))
    const draft = await purchaseService.getPurchase(purchase().id)
    expect(draft.items[0]?.stock?.coverage_days).toBe('4.0')
    expect(draft.items[0]?.category).toBe('Secos')

    const placed = purchase({ status: 'placed', items: [item({ category: null, stock: null, last_purchase: null, packages: null })] })
    mock.onGet(`/purchasing/purchases/${purchase().id}`).replyOnce(200, ok(placed))
    const frozen = await purchaseService.getPurchase(purchase().id)
    expect([frozen.items[0]?.stock, frozen.items[0]?.packages]).toEqual([null, null])
  })

  it('creates and updates with the body of the spec', async () => {
    // case 11
    mock.onPost('/purchasing/purchases').reply(201, ok(purchase()))
    mock.onPatch(`/purchasing/purchases/${purchase().id}`).reply(200, ok(purchase()))

    await purchaseService.createPurchase({ name: 'Compra', items: [] })
    await purchaseService.updatePurchase(purchase().id, { expected_updated_at: 'T', name: 'Outra' })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ name: 'Compra', items: [] })
    expect(JSON.parse(mock.history.patch[0]!.data)).toEqual({ expected_updated_at: 'T', name: 'Outra' })
  })

  it('confirms with the token and discards with a 204', async () => {
    // case 12
    mock.onPost(`/purchasing/purchases/${purchase().id}/confirm`).reply(200, ok(purchase({ status: 'placed' })))
    mock.onDelete(`/purchasing/purchases/${purchase().id}`).reply(204)

    const placed = await purchaseService.confirmPurchase(purchase().id, 'T')
    await expect(purchaseService.discardPurchase(purchase().id)).resolves.toBeUndefined()

    expect(placed.status).toBe('placed')
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ expected_updated_at: 'T' })
  })

  it('searches the items of the purchase and reads the suppliers of an item from the inventory API', async () => {
    // case 13
    mock.onGet('/purchasing/purchases/item-options').reply(200, ok([option()]))
    mock.onGet(`/inventory/items/${FLOUR_REF.id}/suppliers`).reply(200, ok([itemSupplier()]))

    const options = await purchaseService.listPurchaseItemOptions('mil')
    const suppliers = await purchaseService.listItemSuppliers(FLOUR_REF.id)

    expect(mock.history.get[0]?.params).toEqual({ search: 'mil' })
    expect([options[0]?.item.name, suppliers[0]?.supplier.name]).toEqual(['Milho em lata', 'Alvorada'])
  })

  it('refuses an answer outside the contract', async () => {
    // case 14
    mock.onGet(`/purchasing/purchases/${purchase().id}`).replyOnce(200, ok({ ...purchase(), code: 'PD-0001' }))
    await expect(purchaseService.getPurchase(purchase().id)).rejects.toThrow()

    const { items: _items, ...incomplete } = purchase()
    mock.onGet(`/purchasing/purchases/${purchase().id}`).replyOnce(200, ok(incomplete))
    await expect(purchaseService.getPurchase(purchase().id)).rejects.toThrow()
  })
})

describe('purchaseService, recommendations (Purchasing 07 §8.2)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('reads the recommendations', async () => {
    // case 6
    mock.onGet('/purchasing/purchases/recommendations').reply(200, { success: true, data: recommendations(2) })
    const result = await purchaseService.getRecommendations()
    expect(result.items).toHaveLength(2)
    expect(result.items[0]?.suggested_supplier?.name).toBe('Alvorada')
  })

  it('accepts "none" with no items and refuses an unknown reason', async () => {
    // case 7
    mock.onGet('/purchasing/purchases/recommendations').replyOnce(200, { success: true, data: recommendations(0, { consumption_base: 'none' }) })
    await expect(purchaseService.getRecommendations()).resolves.toMatchObject({ consumption_base: 'none', items: [] })

    const bad = recommendations(1)
    ;(bad.items[0] as { reasons: string[] }).reasons = ['mystery']
    mock.onGet('/purchasing/purchases/recommendations').replyOnce(200, { success: true, data: bad })
    await expect(purchaseService.getRecommendations()).rejects.toThrow()
  })

  it('returns only the active packages of an item, by name', async () => {
    // case 8
    const pack = (name: string, active: boolean) => ({ id: crypto.randomUUID(), name, factor: '12.0000', is_active: active, in_use: false })
    mock.onGet(`/inventory/items/${FLOUR_REF.id}`).reply(200, {
      success: true,
      data: { id: FLOUR_REF.id, name: 'Farinha', packages: [pack('saco', true), pack('caixa', true), pack('antiga', false)] },
    })

    const result = await purchaseService.getItemPackages(FLOUR_REF.id)

    expect(result.map((each) => each.name)).toEqual(['caixa', 'saco'])
  })
})

describe('purchaseService, receiving (Purchasing 08 §8.2)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('reads a placed purchase with orders, deliveries, receipts and missed deliveries', async () => {
    // case 10
    const placed = placedPurchase()
    mock.onGet(`/purchasing/purchases/${placed.id}`).reply(200, { success: true, data: placed })

    const result = await purchaseService.getPurchase(placed.id)

    expect(result.orders).toHaveLength(4)
    expect(result.orders[3]!.deliveries[0]!.received_count).toBe(1)
    expect(result.items[0]!.receipt?.movement.code).toBe('MV-FFFFFFF1')
    expect(result.items[1]!.missed_delivery?.id).toBeTruthy()
    expect(result.received_total).toBe('342.40')
  })

  it('posts the delivery and reads the 201', async () => {
    // case 11
    const placed = placedPurchase()
    mock.onPost(`/purchasing/purchases/${placed.id}/deliveries`).reply(201, { success: true, data: placed })
    const body = { supplier_id: null, received: [], missed: [], received_at: '2026-12-18T17:40:00.000Z', without_supplier: false }

    const result = await purchaseService.receiveDelivery(placed.id, body)

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual(body)
    expect(result.id).toBe(placed.id)
  })

  it('refuses a Pedido with an unknown status', async () => {
    // case 12
    const placed = placedPurchase()
    mock.onGet(`/purchasing/purchases/${placed.id}`).reply(200, { success: true, data: { ...placed, orders: [{ ...placed.orders[0], status: 'lost' }] } })
    await expect(purchaseService.getPurchase(placed.id)).rejects.toThrow()
  })
})

describe('purchaseService, closing and adjusting (Purchasing 09 §8.2)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  const placed = placedPurchase()
  const answer = { success: true, data: closedPurchase() }

  it('sends the reason to close and to cancel the purchase', async () => {
    // case 7
    mock.onPost(`/purchasing/purchases/${placed.id}/close`).reply(200, answer)
    mock.onPost(`/purchasing/purchases/${placed.id}/cancel`).reply(200, answer)

    await purchaseService.closePurchase(placed.id, 'Fornecedor sem estoque')
    await purchaseService.cancelPurchase(placed.id, 'Comprada por engano')

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ reason: 'Fornecedor sem estoque' })
    expect(JSON.parse(mock.history.post[1]!.data)).toEqual({ reason: 'Comprada por engano' })
  })

  it('cancels a receipt with the reason and the password as typed', async () => {
    // case 8
    const itemId = placed.items[0]!.id
    mock.onPost(`/purchasing/purchases/${placed.id}/items/${itemId}/cancel-receipt`).reply(200, answer)

    await purchaseService.cancelReceipt(placed.id, itemId, { reason: 'Entrega recusada', password: ' senha com espaço ' })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ reason: 'Entrega recusada', password: ' senha com espaço ' })
  })

  it('corrects a receipt with the unit of the active one and reads the 201', async () => {
    // case 9
    const itemId = placed.items[0]!.id
    mock.onPost(`/purchasing/purchases/${placed.id}/items/${itemId}/correct`).reply(201, answer)
    const body = { quantity: '7', unit: 'kg', total_value: '280.00', without_supplier: false, reason: 'Valor digitado errado', password: 'x' }

    const result = await purchaseService.correctReceipt(placed.id, itemId, body)

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual(body)
    expect(mock.history.post[0]!.data).not.toContain('received_at')
    expect(result.status).toBe('completed')
  })
})

describe('purchaseService, purchase lists (Purchasing 14 §8.2)', () => {
  let mock: MockAdapter
  const detail = purchaseListDetail()

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('lists with page and page_size, and neither status nor search when they are empty', async () => {
    // case 1
    mock.onGet('/purchasing/purchase-lists').replyOnce((config) => {
      expect(config.params).toEqual({ page: 1, page_size: 20 })
      return [200, page([purchaseListRow()])]
    })
    mock.onGet('/purchasing/purchase-lists').replyOnce((config) => {
      expect(config.params).toEqual({ page: 2, page_size: 20, status: 'inactive', search: 'horti' })
      return [200, page([])]
    })

    const first = await purchaseService.listPurchaseLists({ status: 'all', search: '', page: 1 })
    await purchaseService.listPurchaseLists({ status: 'inactive', search: 'horti', page: 2 })

    expect(first.data[0]!.name).toBe('Hortifrúti da semana')
    expect(first.meta.total_items).toBe(1)
  })

  it('reads the detail and refuses an answer without a field of the contract', async () => {
    // case 2
    mock.onGet(`/purchasing/purchase-lists/${LIST_ID}`).replyOnce(200, { success: true, data: detail })
    const { items_with_problem: _gone, ...broken } = detail
    mock.onGet(`/purchasing/purchase-lists/${LIST_ID}`).replyOnce(200, { success: true, data: broken })

    const result = await purchaseService.getPurchaseList(LIST_ID)
    expect(result.items_with_problem).toBe(0)
    await expect(purchaseService.getPurchaseList(LIST_ID)).rejects.toThrow()
  })

  it('creates a list with POST and returns the validated detail', async () => {
    // case 3
    mock.onPost('/purchasing/purchase-lists').reply(201, { success: true, data: detail })
    const body = { name: 'Hortifrúti da semana', frequency: 'weekly' as const, weekdays: [1, 3, 6], item_ids: [FLOUR_REF.id] }

    const result = await purchaseService.createPurchaseList(body)

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual(body)
    expect(result.id).toBe(LIST_ID)
  })

  it('updates with PATCH carrying expected_updated_at and the full item_ids', async () => {
    // case 4
    mock.onPatch(`/purchasing/purchase-lists/${LIST_ID}`).reply(200, { success: true, data: detail })
    const body = { expected_updated_at: detail.updated_at, status: 'inactive' as const, item_ids: [FLOUR_REF.id] }

    await purchaseService.updatePurchaseList(LIST_ID, body)

    expect(JSON.parse(mock.history.patch[0]!.data)).toEqual(body)
  })

  it('deletes with DELETE and reads no body (204)', async () => {
    // case 5
    mock.onDelete(`/purchasing/purchase-lists/${LIST_ID}`).reply(204)

    await expect(purchaseService.deletePurchaseList(LIST_ID)).resolves.toBeUndefined()
    expect(mock.history.delete[0]!.url).toBe(`/purchasing/purchase-lists/${LIST_ID}`)
  })

  it('sends source_list_id on createPurchase only when there is one', async () => {
    // case 6
    mock.onPost('/purchasing/purchases').reply(201, { success: true, data: purchase({ source_list: { id: LIST_ID, name: 'Hortifrúti da semana' } }) })

    const result = await purchaseService.createPurchase({ name: 'Compra', items: [], source_list_id: LIST_ID })
    await purchaseService.createPurchase({ name: 'Compra', items: [] })

    expect(JSON.parse(mock.history.post[0]!.data).source_list_id).toBe(LIST_ID)
    expect(JSON.parse(mock.history.post[1]!.data)).not.toHaveProperty('source_list_id')
    expect(result.source_list).toEqual({ id: LIST_ID, name: 'Hortifrúti da semana' })
  })

  it('accepts source_list as null, with an id, and with a null id (the list was deleted)', async () => {
    // case 7
    const origins = [null, { id: LIST_ID, name: 'Hortifrúti da semana' }, { id: null, name: 'Hortifrúti da semana' }]
    mock.onGet('/purchasing/purchases').reply(200, page(origins.map((source_list) => ({ ...PURCHASE, source_list }))))
    mock.onGet('/purchasing/purchases/p1').reply(200, { success: true, data: purchase({ source_list: { id: null, name: 'Hortifrúti da semana' } }) })

    const result = await purchaseService.listPurchases({ tab: 'purchases', status: 'all', search: '', page: 1, period: NO_PERIOD, supplierId: null })
    const one = await purchaseService.getPurchase('p1')

    expect(result.data.map((row) => row.source_list)).toEqual(origins)
    expect(one.source_list?.id).toBeNull()
  })
})

describe('purchaseService, overview (Purchasing 18 §8.2)', () => {
  let mock: MockAdapter
  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })
  afterEach(() => mock.restore())

  const SUMMARY = { month: '2026-12-01', placed_count: 14, purchased_total: '18450.80', awaiting_receipt_count: 3, draft_count: 2 }
  const SUPPLIER = '11111111-1111-4111-8111-111111111111'

  it('sends date_from, date_to and supplier_id in the Compras tab and none of them in the drafts tab', async () => {
    // case 5
    mock.onGet('/purchasing/purchases').reply(200, { success: true, data: [], meta: { page: 1, page_size: 20, total_items: 0, total_pages: 0 } })
    const filters = { tab: 'purchases', status: 'all', search: '', page: 1, period: { preset: 'personalizado', start: '2026-12-01', end: '2026-12-19' }, supplierId: SUPPLIER } as const

    await purchaseService.listPurchases(filters)
    await purchaseService.listPurchases({ ...filters, tab: 'drafts' })

    expect(mock.history.get[0]?.params).toEqual({ page: 1, page_size: 20, date_from: '2026-12-01', date_to: '2026-12-19', supplier_id: SUPPLIER })
    expect(mock.history.get[1]?.params).toEqual({ page: 1, page_size: 20, status: 'draft' })
  })

  it('reads the summary of the month and refuses a total that is a number', async () => {
    // case 6
    mock.onGet('/purchasing/purchases/summary').replyOnce(200, { success: true, data: SUMMARY })
    await expect(purchaseService.getPurchasesSummary()).resolves.toEqual(SUMMARY)

    mock.onGet('/purchasing/purchases/summary').replyOnce(200, { success: true, data: { ...SUMMARY, purchased_total: 18450.8 } })
    await expect(purchaseService.getPurchasesSummary()).rejects.toThrow()
  })

  it('lists the suppliers for the filter with page_size=100 and no status', async () => {
    // case 7
    mock.onGet('/inventory/suppliers').reply(200, {
      success: true,
      data: [{ id: SUPPLIER, name: 'Ceasa Central', is_active: false, primary_vendor: null, vendor_count: 0, item_count: 0, updated_at: '2026-12-01T12:00:00.000Z' }],
      meta: { page: 1, page_size: 100, total_items: 1, total_pages: 1 },
    })

    const result = await supplierService.listSupplierOptions()

    expect(mock.history.get[0]?.params).toEqual({ page: 1, page_size: 100 })
    expect(result).toEqual({ options: [{ id: SUPPLIER, name: 'Ceasa Central', is_active: false }], total: 1 })
  })
})

describe('purchaseService.getPriceAnalysis (Purchasing 19 §8.2)', () => {
  let mock: MockAdapter
  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })
  afterEach(() => mock.restore())

  it('reads /purchasing/purchases/{id}/price-analysis and validates the answer', async () => {
    // case 10
    const analysis = priceAnalysis()
    mock.onGet(`/purchasing/purchases/${analysis.purchase_id}/price-analysis`).reply(200, { success: true, data: analysis })
    await expect(purchaseService.getPriceAnalysis(analysis.purchase_id)).resolves.toMatchObject({ code: 'CP-0041', totals: { difference: '19.70' } })

    const { quantity_effect: _removed, ...totals } = analysis.totals
    mock.onGet(`/purchasing/purchases/${analysis.purchase_id}/price-analysis`).reply(200, { success: true, data: { ...analysis, totals } })
    await expect(purchaseService.getPriceAnalysis(analysis.purchase_id)).rejects.toThrow()
  })
})
