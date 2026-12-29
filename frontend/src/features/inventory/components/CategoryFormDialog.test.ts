import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, nextTick, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { inventoryService } from '../service'
import type { Category } from '../types'
import CategoryFormDialog from './CategoryFormDialog.vue'

const CATEGORY: Category = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Carnes',
  is_active: true,
  item_count: 0,
  created_at: '2026-10-07T15:00:00Z',
  updated_at: '2026-10-07T15:00:00Z',
}

function apiError(status: number, code: string, message: string, field: string | null = null): AxiosError {
  const headers = new AxiosHeaders()
  return new AxiosError(message, 'ERR', undefined, undefined, {
    status,
    statusText: '',
    headers,
    config: { headers },
    data: { success: false, error: { code, message, field, details: [] } },
  })
}

function setup(category: Pick<Category, 'id' | 'name'> | null = null) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  const open = ref(true)
  const saved = vi.fn()
  const gone = vi.fn()
  const wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(CategoryFormDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            category,
            onSaved: saved,
            onGone: gone,
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { wrapper, open, saved, gone, invalidate }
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

describe('CategoryFormDialog', () => {
  it('creates a category and reloads the inventory', async () => {
    // case 12
    const created = { ...CATEGORY, name: 'Congelados' }
    const create = vi.spyOn(inventoryService, 'createCategory').mockResolvedValue(created)
    const { open, saved, invalidate } = setup()
    await flushPromises()

    await typeName('Congelados')
    await submit()

    expect(create).toHaveBeenCalledWith('Congelados')
    expect(saved).toHaveBeenCalledWith(created, true)
    expect(open.value).toBe(false)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('renames starting from the current name', async () => {
    // case 13
    const rename = vi.spyOn(inventoryService, 'renameCategory').mockResolvedValue({ ...CATEGORY, name: 'Carnes Bovinas' })
    const { saved } = setup(CATEGORY)
    await flushPromises()
    expect(input().value).toBe('Carnes')

    await typeName('Carnes Bovinas')
    await submit()

    expect(rename).toHaveBeenCalledWith(CATEGORY.id, 'Carnes Bovinas')
    expect(saved).toHaveBeenCalledWith(expect.objectContaining({ name: 'Carnes Bovinas' }), false)
  })

  it('refuses an empty name without calling the API', async () => {
    // case 14
    const create = vi.spyOn(inventoryService, 'createCategory')
    setup()
    await flushPromises()

    await submit()

    expect(dialogText()).toContain('Informe o nome da categoria.')
    expect(create).not.toHaveBeenCalled()
  })

  it('shows a repeated name on the field and focuses it', async () => {
    // case 15
    const message = 'Já existe uma categoria com este nome.'
    vi.spyOn(inventoryService, 'createCategory').mockRejectedValue(apiError(409, 'CATEGORY_ALREADY_EXISTS', message, 'name'))
    const { open } = setup()
    await flushPromises()

    await typeName('Carnes')
    await submit()

    expect(dialogText()).toContain(message)
    expect(input().getAttribute('aria-invalid')).toBe('true')
    expect(document.activeElement).toBe(input())
    expect(open.value).toBe(true)
  })

  it('shows the limit error in an alert', async () => {
    // case 16
    const message = 'Limite de 200 categorias atingido. Exclua ou reaproveite uma categoria existente.'
    vi.spyOn(inventoryService, 'createCategory').mockRejectedValue(apiError(409, 'CATEGORY_LIMIT_REACHED', message))
    const { open } = setup()
    await flushPromises()

    await typeName('Congelados')
    await submit()

    expect(document.querySelector('[role="dialog"] [role="alert"], [role="dialog"] [role="status"]')?.textContent).toContain(message)
    expect(open.value).toBe(true)
  })

  it('tells "gone" and closes when the category no longer exists', async () => {
    // case 17
    vi.spyOn(inventoryService, 'renameCategory').mockRejectedValue(apiError(404, 'CATEGORY_NOT_FOUND', 'Categoria não encontrada.'))
    const { open, gone } = setup(CATEGORY)
    await flushPromises()

    await submit()

    expect(gone).toHaveBeenCalled()
    expect(open.value).toBe(false)
  })

  it('starts from scratch at each opening', async () => {
    // case 18
    vi.spyOn(inventoryService, 'createCategory').mockRejectedValue(
      apiError(409, 'CATEGORY_ALREADY_EXISTS', 'Já existe uma categoria com este nome.', 'name'),
    )
    const { open } = setup()
    await flushPromises()
    await typeName('Carnes')
    await submit()

    open.value = false
    await flushPromises()
    open.value = true
    await flushPromises()

    expect(input().value).toBe('')
    expect(dialogText()).not.toContain('Já existe')
  })

  it('does not send twice while saving', async () => {
    // case 19
    let finish!: (category: Category) => void
    const create = vi
      .spyOn(inventoryService, 'createCategory')
      .mockReturnValue(new Promise<Category>((resolve) => (finish = resolve)))
    setup()
    await flushPromises()
    await typeName('Congelados')

    await submit()
    await submit()

    expect(create).toHaveBeenCalledTimes(1)
    const save = [...document.querySelectorAll('[role="dialog"] button')].find((button) => button.textContent?.includes('Salvar'))
    expect(save?.getAttribute('aria-busy') === 'true' || save?.hasAttribute('disabled')).toBe(true)
    finish({ ...CATEGORY, name: 'Congelados' })
    await flushPromises()
  })

  it('renames a row of a group, which has no created_at', async () => {
    // Inventory 48 · case 73
    const rename = vi.spyOn(inventoryService, 'renameCategory').mockResolvedValue({ ...CATEGORY, name: 'Aves' })
    const { saved } = setup({ id: CATEGORY.id, name: 'Frango' })
    await flushPromises()
    expect(input().value).toBe('Frango')

    await typeName('Aves')
    await submit()

    expect(rename).toHaveBeenCalledWith(CATEGORY.id, 'Aves')
    expect(saved).toHaveBeenCalledWith(expect.objectContaining({ name: 'Aves' }), false)
  })
})
