import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { supplierService } from './service'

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
