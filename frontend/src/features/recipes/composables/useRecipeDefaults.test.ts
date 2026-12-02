import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent } from 'vue'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { useRecipeDefaults } from './useRecipeDefaults'

const mock = new MockAdapter(http)

async function setup() {
  let api!: ReturnType<typeof useRecipeDefaults>
  mount(
    defineComponent({
      setup() {
        api = useRecipeDefaults()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
  return api
}

beforeEach(() => {
  configureSession({ getAccessToken: () => 'access-1', refreshSession: () => Promise.reject(new Error('no refresh')), onSessionExpired: () => {} })
})

afterEach(() => {
  mock.reset()
})

describe('useRecipeDefaults', () => {
  it('reads and validates the default markup of the restaurant', async () => {
    // Tech-spec 18 case 1
    mock.onGet('/recipes/recipes/defaults').reply(200, { success: true, data: { default_markup: '3.10' } })

    const { data } = await setup()

    expect(data.value).toEqual({ default_markup: '3.10' })
  })

  it('fails the query on a response outside the contract', async () => {
    // Tech-spec 18 case 2
    mock.onGet('/recipes/recipes/defaults').reply(200, { success: true, data: { default_markup: 3.1 } })

    const { data, isError } = await setup()

    expect(isError.value).toBe(true)
    expect(data.value).toBeUndefined()
  })
})
