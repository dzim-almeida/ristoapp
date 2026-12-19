import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { purchaseService, supplierService } from './service'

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

    const result = await purchaseService.listPurchases({ tab: 'purchases', status: 'all', search: '', page: 1 })

    expect(mock.history.get[0]?.params).toEqual({ page: 1, page_size: 20 })
    expect(result.data[0]?.code).toBe('CP-0042')
  })

  it('asks the drafts with status=draft and the search', async () => {
    // case 7
    mock.onGet('/purchasing/purchases').reply(200, page([]))

    await purchaseService.listPurchases({ tab: 'drafts', status: 'all', search: '42', page: 1 })

    expect(mock.history.get[0]?.params).toEqual({ page: 1, page_size: 20, status: 'draft', search: '42' })
  })

  it('accepts a purchase without suppliers and dates, and refuses a bad code or a missing field', async () => {
    // case 8
    mock.onGet('/purchasing/purchases').replyOnce(200, page([{ ...PURCHASE, supplier_names: [], suppliers_count: 0, placed_at: null }]))
    await expect(purchaseService.listPurchases({ tab: 'purchases', status: 'all', search: '', page: 1 })).resolves.toBeDefined()

    mock.onGet('/purchasing/purchases').replyOnce(200, page([{ ...PURCHASE, code: 'PD-0042' }]))
    await expect(purchaseService.listPurchases({ tab: 'purchases', status: 'all', search: '', page: 1 })).rejects.toThrow()

    const { items_count: _omitted, ...incomplete } = PURCHASE
    mock.onGet('/purchasing/purchases').replyOnce(200, page([incomplete]))
    await expect(purchaseService.listPurchases({ tab: 'purchases', status: 'all', search: '', page: 1 })).rejects.toThrow()
  })
})
