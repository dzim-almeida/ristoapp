import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, nextTick, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { recipesService } from '../service'
import type { RecipeCategory } from '../types'
import RecipeCategoryFormDialog from './RecipeCategoryFormDialog.vue'

const CATEGORY: RecipeCategory = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Massas',
  is_active: true,
  recipe_count: 0,
  groups: ['dish'],
  created_at: '2026-10-21T15:00:00Z',
  updated_at: '2026-10-21T15:00:00Z',
}

async function setup(category: RecipeCategory | null = null, group: 'dish' | 'production' = 'dish') {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  const open = ref(true)
  const saved = vi.fn()
  mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(RecipeCategoryFormDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            category,
            group,
            onSaved: saved,
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
  return { open, saved, invalidate }
}

const input = () => document.querySelector<HTMLInputElement>('[role="dialog"] input[name="name"]')!
const dialogText = () => document.querySelector('[role="dialog"]')?.textContent ?? ''

async function typeName(value: string) {
  input().value = value
  input().dispatchEvent(new Event('input'))
  await nextTick()
}

async function submit() {
  document.querySelector<HTMLFormElement>('[role="dialog"] form')!.dispatchEvent(new Event('submit', { cancelable: true }))
  await flushPromises()
}

afterEach(() => {
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('RecipeCategoryFormDialog', () => {
  it('creates a category and reloads the recipes', async () => {
    const create = vi.spyOn(recipesService, 'createCategory').mockResolvedValue({ ...CATEGORY, name: 'Sobremesas' })
    const { open, saved, invalidate } = await setup()
    expect(dialogText()).toContain('Nova categoria')

    await typeName(' Sobremesas ')
    await submit()

    expect(create).toHaveBeenCalledWith('Sobremesas', 'dish')
    expect(saved).toHaveBeenCalledWith({ ...CATEGORY, name: 'Sobremesas' }, true)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['recipes'] })
    expect(open.value).toBe(false)
  })

  it('creates in the group it was opened for', async () => {
    // Tech-spec 21 case 13
    const create = vi.spyOn(recipesService, 'createCategory').mockResolvedValue({ ...CATEGORY, groups: ['production'] })
    await setup(null, 'production')

    await typeName('Caldos')
    await submit()

    expect(create).toHaveBeenCalledWith('Caldos', 'production')
  })

  it('shows the limit of the group as the message of the dialog', async () => {
    const message = 'Este grupo já tem 15 categorias.'
    vi.spyOn(recipesService, 'createCategory').mockRejectedValue(new ApiError(409, 'RECIPE_GROUP_CATEGORY_LIMIT_REACHED', message))
    const { open } = await setup()

    await typeName('Caldos')
    await submit()

    expect(open.value).toBe(true)
    expect(dialogText()).toContain(message)
  })

  it('keeps the dialog open with a repeated name on the field', async () => {
    // case 08
    const message = 'Já existe uma categoria com este nome.'
    vi.spyOn(recipesService, 'renameCategory').mockRejectedValue(new ApiError(409, 'CATEGORY_ALREADY_EXISTS', message))
    const { open } = await setup(CATEGORY)
    expect(dialogText()).toContain('Renomear categoria')

    await typeName('Bebidas')
    await submit()

    expect(open.value).toBe(true)
    expect(dialogText()).toContain(message)
  })
})
