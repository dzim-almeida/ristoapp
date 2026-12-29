import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { recipesService } from '../service'
import type { RecipeCategory } from '../types'
import { useRecipeCategoryActions } from './useRecipeCategoryActions'

const CATEGORY: RecipeCategory = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Massas',
  is_active: true,
  recipe_count: 0,
  groups: ['dish'],
  created_at: '2026-10-21T13:00:00Z',
  updated_at: '2026-10-21T13:00:00Z',
}

function setup() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  let api!: ReturnType<typeof useRecipeCategoryActions>
  mount(
    defineComponent({
      setup() {
        api = useRecipeCategoryActions()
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

describe('useRecipeCategoryActions', () => {
  it('deactivates after the confirmation and reloads the recipes', async () => {
    const setStatus = vi.spyOn(recipesService, 'setCategoryStatus').mockResolvedValue({ ...CATEGORY, is_active: false })
    const { api, invalidate } = setup()

    api.request({ kind: 'deactivate' }, CATEGORY)
    expect(api.confirmation.value?.title).toBe('Inativar Massas?')
    await api.confirm()

    expect(setStatus).toHaveBeenCalledWith(CATEGORY.id, false)
    expect(api.notice.value).toBe('Massas foi inativada.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['recipes'] })
  })

  it('explains a category with recipes and offers to deactivate it', () => {
    const { api } = setup()

    api.request({ kind: 'delete' }, { ...CATEGORY, recipe_count: 4 })

    expect(api.confirmation.value).toEqual({
      title: 'Massas tem 4 fichas',
      body: 'Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a.',
      confirmLabel: 'Inativar',
      tone: 'neutral',
    })
  })

  it('turns a delete refused with CATEGORY_IN_USE into the explanation with "Inativar"', async () => {
    // case 09
    const message = 'Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a.'
    vi.spyOn(recipesService, 'deleteCategory').mockRejectedValue(new ApiError(409, 'CATEGORY_IN_USE', message))
    const { api } = setup()

    api.request({ kind: 'delete' }, CATEGORY)
    expect(api.confirmation.value?.confirmLabel).toBe('Excluir')
    await api.confirm()
    await flushPromises()

    expect(api.confirmation.value?.body).toBe(message)
    expect(api.confirmation.value?.confirmLabel).toBe('Inativar')
  })
})
