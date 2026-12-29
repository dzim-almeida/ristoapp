import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref, type Ref } from 'vue'

import { http } from '@/shared/api/client'
import { ApiError } from '@/shared/api/errors'
import { configureSession } from '@/shared/api/session'

import { inventoryService } from '../service'
import type { ItemKind } from '../types'
import { useInventorySummary } from './useInventorySummary'
import { useRecipeByItem } from './useRecipeByItem'

const ITEM_ID = '3fa85f64-5717-4562-b3fc-2c963f66afa6'
const RECIPE_URL = `/recipes/recipes/by-item/${ITEM_ID}`

let mock: MockAdapter
let queryClient: QueryClient

function mountWith<T>(use: () => T): T {
  let api!: T
  mount(
    defineComponent({
      setup() {
        api = use()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return api
}

beforeEach(() => {
  configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
  mock = new MockAdapter(http)
  queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
})

afterEach(() => {
  mock.restore()
  vi.restoreAllMocks()
})

describe('useInventorySummary', () => {
  it('asks the cards of the chosen groups, with the groups in the key', async () => {
    // Inventory 49 · case 07
    const GROUP = '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b'
    mock.onGet('/inventory/items/summary').reply(200, {
      success: true,
      data: { total_stock_value: null, active_items: 2, below_minimum: 0, active_categories: 1 },
    })
    const groupIds: Ref<string[]> = ref([GROUP])

    mountWith(() => useInventorySummary(groupIds))
    await flushPromises()

    expect(mock.history.get[0]!.params).toEqual({ group_id: [GROUP] })
    expect(queryClient.getQueryData(['inventory', 'summary', [GROUP]])).toBeDefined()

    groupIds.value = []
    await flushPromises()
    expect(mock.history.get[1]!.params).toEqual({})
  })

  it('asks nothing while disabled (the cook has no cards)', async () => {
    mock.onGet('/inventory/items/summary').reply(200, { success: true, data: {} })

    mountWith(() => useInventorySummary(ref([]), ref(false)))
    await flushPromises()

    expect(mock.history.get).toHaveLength(0)
  })
})

describe('useRecipeByItem', () => {
  it('does not ask for a raw item', async () => {
    // Inventory 13 · case 08
    mountWith(() => useRecipeByItem(ref(ITEM_ID), ref<ItemKind>('raw')))
    await flushPromises()

    expect(mock.history.get).toHaveLength(0)
  })

  it('answers the recipe of a semi-prepared item', async () => {
    mock.onGet(RECIPE_URL).reply(200, {
      success: true,
      data: {
        recipe: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', code: 'REC-001', name: 'Molho Pomodoro', is_active: true },
        unit: 'kg',
        cost_per_unit: '13.6400',
      },
    })

    const api = mountWith(() => useRecipeByItem(ref(ITEM_ID), ref<ItemKind>('semi_prepared')))
    await flushPromises()

    expect(api.recipe.value?.recipe.name).toBe('Molho Pomodoro')
  })

  it('reads a 404 as "no recipe", without an error', async () => {
    // Inventory 13 · case 09
    // The service answers ApiError (as the other composable tests): the mock adapter's errors
    // are not instances of AxiosError
    vi.spyOn(inventoryService, 'getRecipeByItem').mockRejectedValue(
      new ApiError(404, 'RECIPE_NOT_FOUND', 'Ficha técnica não encontrada.'),
    )

    const api = mountWith(() => useRecipeByItem(ref(ITEM_ID), ref<ItemKind>('semi_prepared')))
    await flushPromises()

    expect(api.recipe.value).toBeNull()
    expect(api.query.error.value).toBeNull()
  })
})
