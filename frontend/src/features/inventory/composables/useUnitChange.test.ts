import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { ApiError } from '@/shared/api/errors'

import { CHEESE, unitChangePreview, unitChangeRecipe } from '../components/unit-change.fixtures'
import { UNIT_CHANGE_DEBOUNCE_MS } from '../constants'
import type { UnitChangePreview } from '../schemas/unit-change.schema'
import { inventoryService } from '../service'
import type { Item } from '../types'
import { useUnitChange } from './useUnitChange'

const item = ref<Item | undefined>()
let change: ReturnType<typeof useUnitChange>
let wrapper: ReturnType<typeof mount>
const ask = vi.spyOn(inventoryService, 'previewUnitChange')

async function type(quantity: string | null): Promise<void> {
  change.values.value = { ...change.values.value, unit: 'un', quantity }
  await flushPromises()
}
async function settle(): Promise<void> {
  await vi.advanceTimersByTimeAsync(UNIT_CHANGE_DEBOUNCE_MS)
  await flushPromises()
}

beforeEach(async () => {
  vi.useFakeTimers()
  setActivePinia(createPinia())
  item.value = CHEESE
  ask.mockReset().mockResolvedValue(unitChangePreview())
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })
  wrapper = mount(
    { setup: () => ((change = useUnitChange(item)), () => null) },
    { global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
})
afterEach(() => {
  wrapper.unmount()
  vi.useRealTimers()
})

describe('useUnitChange', () => {
  it('asks once after the person stops typing', async () => {
    // case 6
    await type('5')
    await vi.advanceTimersByTimeAsync(UNIT_CHANGE_DEBOUNCE_MS - 50)
    await type('50')
    expect(change.isPreviewing.value).toBe(true)
    await settle()
    expect(ask.mock.calls).toEqual([[CHEESE.id, { unit: 'un', new_quantity: '50' }]])
    expect(change.preview.value?.new_item.stock).toBe('50.000')
    expect(change.isPreviewing.value).toBe(false)

    await type('0')
    expect([change.preview.value, change.typedError.value]).toEqual([null, 'Informe uma quantidade maior que zero.'])
    await settle()
    expect(ask).toHaveBeenCalledTimes(1)
  })

  it('throws away the answer of an older question', async () => {
    // case 6
    const answers: ((preview: UnitChangePreview) => void)[] = []
    ask.mockImplementation(() => new Promise((resolve) => answers.push(resolve)))
    await type('5')
    await settle()
    await type('50')
    await settle()
    answers[1]!(unitChangePreview({ old_item_name: 'second' }))
    await flushPromises()
    answers[0]!(unitChangePreview({ old_item_name: 'first' }))
    await flushPromises()
    expect(change.preview.value?.old_item_name).toBe('second')
  })

  it('forgets the corrections of another conversion', async () => {
    await type('50')
    await settle()
    change.corrections.value = { [unitChangeRecipe().recipe_id]: '2.000' }
    await type('500')
    expect(change.corrections.value).toEqual({})
  })

  it('asks for the quantity again when the stock appears or runs out', async () => {
    await type('50')
    await settle()
    item.value = { ...CHEESE, stock: '0.000' }
    await flushPromises()
    expect([change.hasStock.value, change.values.value.quantity, change.preview.value]).toEqual([false, null, null])
  })

  it('says why a preview failed, under its field when it has one', async () => {
    ask.mockRejectedValueOnce(new ApiError(422, 'VALIDATION_ERROR', 'Verifique.', { new_quantity: 'Muito grande.' }))
    await type('50')
    await settle()
    expect(change.problem.value).toEqual({ message: 'Muito grande.', field: 'quantity' })
    ask.mockRejectedValueOnce(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão.'))
    await type('60')
    await settle()
    expect(change.problem.value).toEqual({ message: 'Sem conexão.' })
    await change.retryPreview()
    expect([change.problem.value, change.preview.value?.review_token]).toEqual([null, 'a'.repeat(64)])
  })
})
