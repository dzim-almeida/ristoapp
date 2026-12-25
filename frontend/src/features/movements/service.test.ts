import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { toComboboxOption } from './composables/useItemSearch'
import { declaredLossesService, movementsService } from './service'

const mock = new MockAdapter(http)

/** An item without a category, optional since Inventory 47. */
const PLAIN = { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Picanha', sku: null, category: null, unit: 'kg', stock: '9.200' }
const answer = { success: true, data: [PLAIN], meta: { page: 1, page_size: 20, total_items: 1, total_pages: 1 } }

beforeEach(() => {
  configureSession({
    getAccessToken: () => null,
    refreshSession: () => Promise.reject(new Error('no refresh in these tests')),
    onSessionExpired: () => {},
  })
  mock.onGet('/inventory/items').reply(200, answer)
})

afterEach(() => {
  mock.reset()
})

describe('item search of the movements', () => {
  it('reads and shows an item without a category', async () => {
    const [item] = await movementsService.searchItems('pic')

    expect(toComboboxOption(item!)).toEqual({ value: PLAIN.id, label: 'Picanha', description: 'Sem categoria · Saldo 9,2 kg' })
  })

  it('reads an item without a category in the loss dialog', async () => {
    expect(await declaredLossesService.searchItems('pic')).toEqual([{ id: PLAIN.id, name: 'Picanha', unit: 'kg', category: null }])
  })
})
