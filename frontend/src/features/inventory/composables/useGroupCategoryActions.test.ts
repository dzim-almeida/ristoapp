import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { inventoryService } from '../service'
import type { Category, GroupCategory, GroupDetail } from '../types'
import { useGroupCategoryActions } from './useGroupCategoryActions'

const GROUP: GroupDetail = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Carnes e Aves',
  is_system: false,
  counts_in_cmv: true,
  category_count: 1,
  item_count: 0,
  created_at: '2026-10-07T15:00:00Z',
  updated_at: '2026-10-07T15:00:00Z',
  categories: [],
}
const CATEGORY: GroupCategory = { id: '5c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Aves', is_active: true, item_count: 0 }
const CATEGORY_ROW: Category = {
  ...CATEGORY,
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
  let api!: ReturnType<typeof useGroupCategoryActions>
  mount(
    defineComponent({
      setup() {
        api = useGroupCategoryActions(ref(GROUP))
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

describe('useGroupCategoryActions', () => {
  it('deactivates after saying it hits every group', async () => {
    // case 44
    const setStatus = vi.spyOn(inventoryService, 'setCategoryStatus').mockResolvedValue({ ...CATEGORY_ROW, is_active: false })
    const { api, invalidate } = setup()

    api.request({ kind: 'deactivate' }, CATEGORY)

    expect(api.confirmation.value?.title).toBe('Inativar Aves?')
    expect(api.confirmation.value?.body).toBe(
      'A categoria deixa de aparecer para novos insumos em todos os grupos. Os insumos que já a usam continuam com ela.',
    )
    expect(setStatus).not.toHaveBeenCalled()

    await api.confirm()

    expect(setStatus).toHaveBeenCalledWith(CATEGORY.id, false)
    expect(api.notice.value).toBe('Aves foi inativada.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('reactivates at once, without confirmation', async () => {
    // case 45
    const setStatus = vi.spyOn(inventoryService, 'setCategoryStatus').mockResolvedValue(CATEGORY_ROW)
    const { api, invalidate } = setup()

    api.request({ kind: 'reactivate' }, { ...CATEGORY, is_active: false })
    await vi.waitFor(() => expect(api.notice.value).toBe('Aves foi reativada.'))

    expect(api.confirmOpen.value).toBe(false)
    expect(setStatus).toHaveBeenCalledWith(CATEGORY.id, true)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('unlinks a category with no items after the confirmation', async () => {
    // case 46
    const unlink = vi.spyOn(inventoryService, 'unlinkCategory').mockResolvedValue()
    const { api, invalidate } = setup()

    api.request({ kind: 'unlink' }, CATEGORY)

    expect(api.confirmation.value?.title).toBe('Desvincular Aves?')
    expect(api.confirmation.value?.body).toBe(
      'A categoria deixa de pertencer ao grupo Carnes e Aves. Ela continua cadastrada e vinculada aos outros grupos, se houver.',
    )
    expect(api.confirmation.value?.confirmLabel).toBe('Desvincular')

    await api.confirm()

    expect(unlink).toHaveBeenCalledWith(GROUP.id, CATEGORY.id)
    expect(api.notice.value).toBe('Aves foi desvinculada do grupo.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('only explains a category with items: no call, with a way to its items', () => {
    // case 47
    const unlink = vi.spyOn(inventoryService, 'unlinkCategory')
    const { api } = setup()

    api.request({ kind: 'unlink' }, { ...CATEGORY, item_count: 12 })

    expect(api.confirmOpen.value).toBe(false)
    expect(api.explanation.value?.title).toBe('Não é possível desvincular Aves')
    expect(api.explanation.value?.body).toBe(
      '12 insumos do grupo Carnes e Aves usam esta categoria. Mude a categoria desses insumos e tente novamente.',
    )
    expect(api.explanation.value?.action).toEqual({
      label: 'Ver insumos',
      to: { name: 'estoque-visao-geral', query: { categoria: CATEGORY.id } },
    })
    expect(unlink).not.toHaveBeenCalled()

    api.closeExplanation()
    api.request({ kind: 'unlink' }, { ...CATEGORY, item_count: 1 })
    expect(api.explanation.value?.body).toBe(
      '1 insumo do grupo Carnes e Aves usa esta categoria. Mude a categoria desse insumo e tente novamente.',
    )
  })

  it('swaps to the explanation with the API text on CATEGORY_IN_USE_IN_GROUP', async () => {
    // case 48
    const message = '3 insumos do grupo Carnes e Aves usam esta categoria.'
    vi.spyOn(inventoryService, 'unlinkCategory').mockRejectedValue(apiError(409, 'CATEGORY_IN_USE_IN_GROUP', message))
    const { api, invalidate } = setup()
    api.request({ kind: 'unlink' }, CATEGORY)

    await api.confirm()

    expect(api.confirmOpen.value).toBe(false)
    expect(api.explanation.value?.body).toBe(message)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('handles a gone category, a gone group and a locked system group', async () => {
    // case 49
    const unlink = vi.spyOn(inventoryService, 'unlinkCategory')
    const { api } = setup()

    unlink.mockRejectedValueOnce(apiError(404, 'CATEGORY_NOT_FOUND', 'Categoria não encontrada.'))
    api.request({ kind: 'unlink' }, CATEGORY)
    await api.confirm()
    expect(api.notice.value).toBe('Esta categoria não existe mais. A lista foi atualizada.')
    expect(api.groupGone.value).toBe(false)

    unlink.mockRejectedValueOnce(apiError(404, 'GROUP_NOT_FOUND', 'Grupo não encontrado.'))
    api.request({ kind: 'unlink' }, CATEGORY)
    await api.confirm()
    expect(api.groupGone.value).toBe(true)

    unlink.mockRejectedValueOnce(apiError(409, 'GROUP_SYSTEM_LOCKED', 'O grupo Produção é mantido pelo sistema e não pode ser alterado.'))
    api.request({ kind: 'unlink' }, CATEGORY)
    await api.confirm()
    expect(api.notice.value).toBe('O grupo Produção é mantido pelo sistema e não pode ser alterado.')
    expect(api.noticeTone.value).toBe('danger')
  })

  it('shows a failed reactivation as a danger notice', async () => {
    vi.spyOn(inventoryService, 'setCategoryStatus').mockRejectedValue(apiError(403, 'FORBIDDEN_ROLE', 'Sem permissão.'))
    const { api } = setup()

    api.request({ kind: 'reactivate' }, { ...CATEGORY, is_active: false })
    await vi.waitFor(() => expect(api.notice.value).toBe('Sem permissão.'))

    expect(api.noticeTone.value).toBe('danger')
  })
})
