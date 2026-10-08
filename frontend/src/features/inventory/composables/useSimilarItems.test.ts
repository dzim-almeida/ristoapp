import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { inventoryService } from '../service'
import { useSimilarItems } from './useSimilarItems'

const ITEM = (name: string, isExact = false, isActive = true) => ({
  id: crypto.randomUUID(),
  name,
  is_active: isActive,
  is_exact: isExact,
})

function setup() {
  const name = ref('')
  let api!: ReturnType<typeof useSimilarItems>
  mount(
    defineComponent({
      setup() {
        api = useSimilarItems(name)
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  return { name, api }
}

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useSimilarItems', () => {
  it('does not ask for short names', async () => {
    // case 13
    const find = vi.spyOn(inventoryService, 'findSimilarItems').mockResolvedValue([])
    const { name } = setup()

    name.value = 'Mu'
    await vi.advanceTimersByTimeAsync(400)

    expect(find).not.toHaveBeenCalled()
  })

  it('asks once, 300 ms after the last key', async () => {
    // case 14
    const find = vi.spyOn(inventoryService, 'findSimilarItems').mockResolvedValue([])
    const { name } = setup()

    name.value = 'Muça'
    await vi.advanceTimersByTimeAsync(100)
    name.value = 'Muçarela'
    await vi.advanceTimersByTimeAsync(299)
    expect(find).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()

    expect(find).toHaveBeenCalledTimes(1)
    expect(find.mock.calls[0]![0]).toBe('Muçarela')
  })

  it('splits the exact name from the similar ones', async () => {
    // case 15
    vi.spyOn(inventoryService, 'findSimilarItems').mockResolvedValue([
      ITEM('Mussarela', true),
      ITEM('Muzzarela'),
      ITEM('Mussarela Búfala', false, false),
    ])
    const { name, api } = setup()

    name.value = 'mussarela'
    await vi.advanceTimersByTimeAsync(300)
    await flushPromises()

    expect(api.exact.value?.name).toBe('Mussarela')
    expect(api.similar.value.map((item) => item.name)).toEqual(['Muzzarela', 'Mussarela Búfala'])
  })

  it('shows nothing when the request fails', async () => {
    // case 16
    vi.spyOn(inventoryService, 'findSimilarItems').mockRejectedValue(new Error('Falha'))
    const { name, api } = setup()

    name.value = 'Mussarela'
    await vi.advanceTimersByTimeAsync(300)
    await flushPromises()

    expect(api.exact.value).toBeNull()
    expect(api.similar.value).toEqual([])
  })
})
