import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { recipesService } from '../service'
import type { Recipe, RecipeListItem } from '../types'
import { useRecipeStatusActions } from './useRecipeStatusActions'

const SUB: RecipeListItem = {
  id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  code: 'REC-002',
  name: 'Molho Pomodoro',
  recipe_type: 'sub_recipe',
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Bases, Molhos & Caldos', is_active: true },
  is_active: true,
  cost_per_portion: '13.64',
  menu_price: null,
  cmv_percent: null,
  health: null,
  missing_cost: false,
  has_shelf_life: true,
  consolidated_cost: '136.40',
  yield_quantity: '5.000',
  yield_unit: 'kg',
  cost_per_unit: '27.2800',
  shelf_lives: [],
}

function setup() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  let api!: ReturnType<typeof useRecipeStatusActions>
  mount(
    defineComponent({
      setup() {
        api = useRecipeStatusActions()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { api, invalidate }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useRecipeStatusActions', () => {
  it('asks the usages of a sub-recipe before deactivating it', async () => {
    // case 11
    const usages = {
      total: 2,
      recipes: [
        { id: '11111111-1111-4111-8111-111111111111', code: 'REC-003', name: 'Pizza Margherita', recipe_type: 'final_dish' as const },
        { id: '22222222-2222-4222-8222-222222222222', code: 'REC-004', name: 'Lasanha', recipe_type: 'final_dish' as const },
      ],
    }
    vi.spyOn(recipesService, 'getUsages').mockResolvedValue(usages)
    const patch = vi.spyOn(recipesService, 'setRecipeStatus').mockResolvedValue({} as Recipe)
    const { api, invalidate } = setup()

    await api.request({ kind: 'deactivate' }, SUB)
    expect(api.pending.value).toEqual({ recipe: SUB, usages })

    await api.confirm()
    expect(patch).toHaveBeenCalledWith(SUB.id, false)
    expect(api.notice.value).toBe('Ficha inativada.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['recipes'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('reactivates without a confirmation', async () => {
    // case 12
    const patch = vi.spyOn(recipesService, 'setRecipeStatus').mockResolvedValue({} as Recipe)
    const { api } = setup()

    await api.request({ kind: 'reactivate' }, { ...SUB, is_active: false })

    expect(patch).toHaveBeenCalledWith(SUB.id, true)
    expect(api.pending.value).toBeNull()
    expect(api.notice.value).toBe('Ficha reativada.')
  })

  it('confirms a final dish without asking the usages', async () => {
    const usages = vi.spyOn(recipesService, 'getUsages')
    const { api } = setup()

    await api.request({ kind: 'deactivate' }, { ...SUB, recipe_type: 'final_dish' })

    expect(usages).not.toHaveBeenCalled()
    expect(api.pending.value?.usages).toBeNull()
  })

  it('keeps the API message in the dialog when the deactivation fails', async () => {
    vi.spyOn(recipesService, 'setRecipeStatus').mockRejectedValue(new ApiError(403, 'FORBIDDEN_ROLE', 'Sem permissão.'))
    const { api } = setup()

    await api.request({ kind: 'deactivate' }, { ...SUB, recipe_type: 'final_dish' })
    await api.confirm()

    expect(api.dialogError.value).toBe('Sem permissão.')
    expect(api.pending.value).not.toBeNull()
  })
})
