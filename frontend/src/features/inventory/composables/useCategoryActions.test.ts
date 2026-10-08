import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { inventoryService } from '../service'
import type { Category } from '../types'
import { useCategoryActions } from './useCategoryActions'
import { useSuggestedCategories } from './useSuggestedCategories'

const CATEGORY: Category = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Carnes',
  is_active: true,
  item_count: 0,
  created_at: '2026-10-07T15:00:00Z',
  updated_at: '2026-10-07T15:00:00Z',
}

function apiError(status: number, code: string, message: string): AxiosError {
  const headers = new AxiosHeaders()
  return new AxiosError(message, 'ERR', undefined, undefined, {
    status,
    statusText: '',
    headers,
    config: { headers },
    data: { success: false, error: { code, message, field: null, details: [] } },
  })
}

function setup() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  let api!: ReturnType<typeof useCategoryActions>
  let suggested!: ReturnType<typeof useSuggestedCategories>
  mount(
    defineComponent({
      setup() {
        api = useCategoryActions()
        suggested = useSuggestedCategories()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { api, suggested, invalidate }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useCategoryActions', () => {
  it('deactivates after the confirmation', async () => {
    // case 20
    const setStatus = vi.spyOn(inventoryService, 'setCategoryStatus').mockResolvedValue({ ...CATEGORY, is_active: false })
    const { api, invalidate } = setup()

    api.request({ kind: 'deactivate' }, CATEGORY)
    expect(api.confirmation.value?.title).toBe('Inativar Carnes?')
    expect(api.confirmation.value?.body).toBe(
      'A categoria deixa de aparecer para novos insumos. Os insumos que já a usam continuam com ela.',
    )
    await api.confirm()

    expect(setStatus).toHaveBeenCalledWith(CATEGORY.id, false)
    expect(api.notice.value).toBe('Carnes foi inativada.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('reactivates without confirmation', async () => {
    // case 21
    const setStatus = vi.spyOn(inventoryService, 'setCategoryStatus').mockResolvedValue(CATEGORY)
    const { api } = setup()

    api.request({ kind: 'reactivate' }, { ...CATEGORY, is_active: false })
    await flushPromises()

    expect(api.confirmOpen.value).toBe(false)
    expect(setStatus).toHaveBeenCalledWith(CATEGORY.id, true)
    expect(api.notice.value).toBe('Carnes foi reativada.')
  })

  it('deletes an empty category after the confirmation', async () => {
    // case 22
    const remove = vi.spyOn(inventoryService, 'deleteCategory').mockResolvedValue()
    const { api } = setup()

    api.request({ kind: 'delete' }, CATEGORY)
    expect(api.confirmation.value).toEqual({
      title: 'Excluir Carnes?',
      body: 'A categoria será excluída. Esta ação não pode ser desfeita.',
      confirmLabel: 'Excluir',
      tone: 'danger',
    })
    await api.confirm()

    expect(remove).toHaveBeenCalledWith(CATEGORY.id)
    expect(api.notice.value).toBe('Carnes foi excluída.')
    expect(api.removals.value).toBe(1)
  })

  it('explains an active category with items and offers to deactivate it', async () => {
    // case 23
    const remove = vi.spyOn(inventoryService, 'deleteCategory')
    const setStatus = vi.spyOn(inventoryService, 'setCategoryStatus').mockResolvedValue({ ...CATEGORY, is_active: false })
    const { api } = setup()

    api.request({ kind: 'delete' }, { ...CATEGORY, item_count: 3 })
    expect(api.confirmation.value).toEqual({
      title: 'Carnes tem 3 insumos',
      body: 'Categorias com insumos vinculados não podem ser excluídas. Inative-a para que não apareça em novos cadastros.',
      confirmLabel: 'Inativar categoria',
      tone: 'neutral',
    })
    await api.confirm()

    expect(setStatus).toHaveBeenCalledWith(CATEGORY.id, false)
    expect(remove).not.toHaveBeenCalled()
  })

  it('only explains an inactive category with items', () => {
    // case 24
    const remove = vi.spyOn(inventoryService, 'deleteCategory')
    const setStatus = vi.spyOn(inventoryService, 'setCategoryStatus')
    const { api } = setup()

    api.request({ kind: 'delete' }, { ...CATEGORY, is_active: false, item_count: 1 })

    expect(api.confirmOpen.value).toBe(false)
    expect(api.explanation.value).toEqual({
      title: 'Carnes tem 1 insumo',
      body: 'Categorias com insumos vinculados não podem ser excluídas. Ela já está inativa e não aparece em novos cadastros.',
    })
    expect(remove).not.toHaveBeenCalled()
    expect(setStatus).not.toHaveBeenCalled()
  })

  it('switches to the explanation when an item was linked meanwhile', async () => {
    // case 25
    const message = 'Esta categoria tem insumos vinculados e não pode ser excluída. Inative-a.'
    vi.spyOn(inventoryService, 'deleteCategory').mockRejectedValue(apiError(409, 'CATEGORY_IN_USE', message))
    const { api, invalidate } = setup()

    api.request({ kind: 'delete' }, CATEGORY)
    await api.confirm()

    expect(api.confirmation.value?.body).toBe(message)
    expect(api.confirmation.value?.confirmLabel).toBe('Inativar categoria')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('announces a category that no longer exists', async () => {
    // case 26
    vi.spyOn(inventoryService, 'setCategoryStatus').mockRejectedValue(apiError(404, 'CATEGORY_NOT_FOUND', 'Categoria não encontrada.'))
    const { api, invalidate } = setup()

    api.request({ kind: 'deactivate' }, CATEGORY)
    await api.confirm()

    expect(api.confirmOpen.value).toBe(false)
    expect(api.notice.value).toBe('Esta categoria não existe mais. A lista foi atualizada.')
    expect(invalidate).toHaveBeenCalled()
  })

  it('is busy while an action runs', async () => {
    // case 27
    let finish!: (category: Category) => void
    vi.spyOn(inventoryService, 'setCategoryStatus').mockReturnValue(new Promise<Category>((resolve) => (finish = resolve)))
    const { api } = setup()

    api.request({ kind: 'reactivate' }, CATEGORY)
    await flushPromises()
    expect(api.busy.value).toBe(true)
    api.request({ kind: 'deactivate' }, CATEGORY)
    expect(api.confirmOpen.value).toBe(false)

    finish(CATEGORY)
    await flushPromises()
    expect(api.busy.value).toBe(false)
  })
})

describe('useSuggestedCategories', () => {
  it('creates the suggested categories and reloads', async () => {
    // case 28
    vi.spyOn(inventoryService, 'createSuggestedCategories').mockResolvedValue({ created: [CATEGORY], skipped: [] })
    const { suggested, invalidate } = setup()

    const outcome = await suggested.suggest()

    expect(outcome).toEqual({ message: '1 categoria sugerida foi criada.', tone: 'success' })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('returns the API message on the limit error', async () => {
    // case 29
    const message = 'Limite de 200 categorias atingido. Exclua ou reaproveite uma categoria existente.'
    vi.spyOn(inventoryService, 'createSuggestedCategories').mockRejectedValue(apiError(409, 'CATEGORY_LIMIT_REACHED', message))
    const { suggested } = setup()

    expect(await suggested.suggest()).toEqual({ message, tone: 'danger' })
  })
})
