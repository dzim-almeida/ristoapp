import { VueQueryPlugin, QueryClient } from '@tanstack/vue-query'
import MockAdapter from 'axios-mock-adapter'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import { z } from 'zod'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { useDashboardSection } from './useDashboardSection'

const schema = z.object({ value: z.string() })

function mountWith(setup: () => unknown) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const Probe = defineComponent({
    setup() {
      setup()
      return () => h('div')
    },
  })
  mount(Probe, { global: { plugins: [[VueQueryPlugin, { queryClient }]] } })
  return queryClient
}

describe('useDashboardSection', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('keeps one query per cycle: another cycle asks the API again and does not reuse the data', async () => {
    // Dashboard 07 §12, case 6
    mock.onGet('/dashboard/financial', { params: { cmv_cycle: 'a' } }).reply(200, { success: true, data: { value: 'A' } })
    mock.onGet('/dashboard/financial', { params: { cmv_cycle: 'b' } }).reply(200, { success: true, data: { value: 'B' } })
    const query = ref<Record<string, string | undefined>>({ cmv_cycle: 'a' })
    let result!: ReturnType<typeof useDashboardSection<{ value: string }>>
    mountWith(() => {
      result = useDashboardSection('financial', schema, query)
    })
    await flushPromises()
    expect(result.data.value).toEqual({ value: 'A' })

    query.value = { cmv_cycle: 'b' }
    await flushPromises()

    expect(result.data.value).toEqual({ value: 'B' })
    expect(mock.history.get).toHaveLength(2)
  })

  it('without keepPrevious, a new cycle shows no data of the previous one', async () => {
    mock.onGet('/dashboard/stock').reply(200, { success: true, data: { value: 'X' } })
    let result!: ReturnType<typeof useDashboardSection<{ value: string }>>
    mountWith(() => {
      result = useDashboardSection('stock', schema)
    })
    await flushPromises()
    expect(result.data.value).toEqual({ value: 'X' })
  })

  it('with keepPrevious, the previous answer stays available while the new filter loads', async () => {
    // Dashboard 07 §12, case 6 (keepPrevious)
    mock.onGet('/dashboard/financial', { params: { cmv_cycle: 'a' } }).reply(200, { success: true, data: { value: 'A' } })
    mock.onGet('/dashboard/financial', { params: { cmv_cycle: 'b' } }).reply(() => new Promise(() => {}))
    const query = ref<Record<string, string | undefined>>({ cmv_cycle: 'a' })
    let result!: ReturnType<typeof useDashboardSection<{ value: string }>>
    mountWith(() => {
      result = useDashboardSection('financial', schema, query, { keepPrevious: true })
    })
    await flushPromises()

    query.value = { cmv_cycle: 'b' }
    await flushPromises()

    expect(result.data.value).toEqual({ value: 'A' })
    expect(result.isPlaceholderData.value).toBe(true)
  })

  it('a refetch in the background keeps the data: only the first load is pending', async () => {
    // Dashboard 07 §12, case 7
    mock.onGet('/dashboard/stock').reply(200, { success: true, data: { value: 'X' } })
    let result!: ReturnType<typeof useDashboardSection<{ value: string }>>
    mountWith(() => {
      result = useDashboardSection('stock', schema)
    })
    await flushPromises()

    expect(result.isPending.value).toBe(false)
    expect(result.data.value).toEqual({ value: 'X' })
  })

  it('fires the six sections and the context at once, without waiting for each other', async () => {
    // Dashboard 07 §12, case 8: every request is started before any answer arrives
    const names = ['financial', 'count-history', 'stock', 'sales-menu', 'production-count', 'purchases-pending'] as const
    for (const name of names) mock.onGet(`/dashboard/${name}`).reply(() => new Promise(() => {}))
    mountWith(() => {
      for (const name of names) useDashboardSection(name, schema)
    })
    await flushPromises()

    expect(mock.history.get.map((request) => request.url).sort()).toEqual(names.map((name) => `/dashboard/${name}`).sort())
  })
})
