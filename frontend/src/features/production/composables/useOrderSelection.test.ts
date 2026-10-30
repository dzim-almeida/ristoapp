import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { CHOSEN_MOLHO } from '../fixtures'
import { productionService } from '../service'
import { useOrderSelection } from './useOrderSelection'

function setup() {
  let api!: ReturnType<typeof useOrderSelection>
  mount(
    defineComponent({
      setup() {
        api = useOrderSelection()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  return api
}

afterEach(() => vi.restoreAllMocks())

describe('useOrderSelection', () => {
  it('fills the volume with the yield, refuses a repeated recipe and the 21st', async () => {
    // Production 05 · case 03
    vi.spyOn(productionService, 'getRecipe').mockImplementation(async (id) => ({ ...CHOSEN_MOLHO, id }))
    const api = setup()

    expect(await api.add(CHOSEN_MOLHO.id)).toBe(true)
    expect(api.lines.value[0]).toMatchObject({ quantity: '3', recipeError: null })
    expect(await api.add(CHOSEN_MOLHO.id)).toBe(false)
    for (let index = 1; index < 20; index += 1) {
      await api.add(`6f1c2a3b-4d5e-4f60-8a71-b2c3d4e5f${String(index).padStart(3, '0')}`)
    }
    expect(api.lines.value).toHaveLength(20)
    expect(api.full.value).toBe(true)
    expect(await api.add('6f1c2a3b-4d5e-4f60-8a71-b2c3d4e5f999')).toBe(false)
    expect(api.payload.value).toHaveLength(20)
  })

  it('has no payload while a volume is invalid', async () => {
    vi.spyOn(productionService, 'getRecipe').mockResolvedValue(CHOSEN_MOLHO)
    const api = setup()
    await api.add(CHOSEN_MOLHO.id)

    api.setQuantity(0, '0')
    expect(api.payload.value).toBeNull()
    api.setQuantity(0, '1.5')
    expect(api.payload.value).toEqual([{ recipe_id: CHOSEN_MOLHO.id, quantity: '1.5' }])
  })
})
