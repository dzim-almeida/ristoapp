import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { recipeFormDefaults } from '../schemas/recipe-form.schema'
import { recipesService } from '../service'
import type { RecipeCosting, RecipeFormValues } from '../types'
import { useRecipeCosting } from './useRecipeCosting'

const COSTING = { items: [], ingredients_cost: '0.00', financials: {} } as unknown as RecipeCosting

function setup(enabled = true) {
  const values = ref<RecipeFormValues>(recipeFormDefaults())
  let api!: ReturnType<typeof useRecipeCosting>
  mount(
    defineComponent({
      setup() {
        api = useRecipeCosting(values, ref(enabled))
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  return { values, api }
}

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useRecipeCosting', () => {
  it('asks once, 300 ms after the last of three changes', async () => {
    // case 10
    const preview = vi.spyOn(recipesService, 'previewCosting').mockResolvedValue(COSTING)
    const { values, api } = setup()

    values.value = { ...values.value, menuPrice: '40.00' }
    await vi.advanceTimersByTimeAsync(100)
    values.value = { ...values.value, menuPrice: '41.00' }
    await vi.advanceTimersByTimeAsync(100)
    values.value = { ...values.value, menuPrice: '42.00' }
    await vi.advanceTimersByTimeAsync(299)
    expect(preview).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()

    expect(preview).toHaveBeenCalledTimes(1)
    expect(preview.mock.calls[0]![0]).toMatchObject({ recipe_type: 'final_dish', menu_price: '42.00' })
    expect(api.costing.value).toEqual(COSTING)
  })

  it('never asks for the cook', async () => {
    // case 11
    const preview = vi.spyOn(recipesService, 'previewCosting')
    const { values } = setup(false)

    values.value = { ...values.value, menuPrice: '42.00' }
    await vi.advanceTimersByTimeAsync(1000)

    expect(preview).not.toHaveBeenCalled()
  })

  it('keeps the last values and tells when the preview fails', async () => {
    const preview = vi.spyOn(recipesService, 'previewCosting').mockResolvedValue(COSTING)
    const { values, api } = setup()
    values.value = { ...values.value, menuPrice: '42.00' }
    await vi.advanceTimersByTimeAsync(300)
    await flushPromises()

    preview.mockRejectedValue(new Error('network'))
    values.value = { ...values.value, menuPrice: '43.00' }
    await vi.advanceTimersByTimeAsync(300)
    await flushPromises()

    expect(api.costing.value).toEqual(COSTING)
    expect(api.failed.value).toBe(true)
  })
})
