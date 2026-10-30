import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { MOLHO, preview, previewItem } from '../fixtures'
import { productionService } from '../service'
import type { OrderLinePayload } from '../types'
import { useOrderPreview } from './useOrderPreview'

function setup(initial: OrderLinePayload[] | null) {
  const payload = ref<OrderLinePayload[] | null>(initial)
  let api!: ReturnType<typeof useOrderPreview>
  mount(
    defineComponent({
      setup() {
        api = useOrderPreview(payload)
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  return { api, payload }
}

const line = (quantity: string): OrderLinePayload[] => [{ recipe_id: MOLHO.id, quantity }]

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useOrderPreview', () => {
  it('asks once after three quick changes', async () => {
    // Production 05 · case 04
    vi.useFakeTimers()
    const ask = vi.spyOn(productionService, 'previewOrders').mockResolvedValue(preview([previewItem('tomate')]))
    const { payload } = setup(null)

    payload.value = line('3')
    await vi.advanceTimersByTimeAsync(100)
    payload.value = line('4')
    await vi.advanceTimersByTimeAsync(100)
    payload.value = line('5')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()

    expect(ask).toHaveBeenCalledTimes(1)
    expect(ask).toHaveBeenCalledWith(line('5'))
  })

  it('never asks while a card is invalid', async () => {
    // Production 05 · case 05: the selection gives no payload then
    vi.useFakeTimers()
    const ask = vi.spyOn(productionService, 'previewOrders').mockResolvedValue(preview([previewItem('tomate')]))
    const { api } = setup(null)

    await vi.advanceTimersByTimeAsync(1000)

    expect(ask).not.toHaveBeenCalled()
    expect(api.preview.value).toBeNull()
  })
})
