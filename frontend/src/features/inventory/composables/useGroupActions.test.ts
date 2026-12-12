import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { inventoryService } from '../service'
import type { Group } from '../types'
import { useGroupActions } from './useGroupActions'

const GROUP: Group = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Bebidas',
  is_system: false,
  category_count: 2,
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
  let api!: ReturnType<typeof useGroupActions>
  mount(
    defineComponent({
      setup() {
        api = useGroupActions()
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

describe('useGroupActions', () => {
  it('asks before deleting a group with no items and then deletes it', async () => {
    // case 38
    const remove = vi.spyOn(inventoryService, 'deleteGroup').mockResolvedValue()
    const { api, invalidate } = setup()

    api.request({ kind: 'delete' }, GROUP)

    expect(api.confirmation.value?.title).toBe('Excluir Bebidas?')
    expect(api.confirmation.value?.body).toBe(
      'O grupo será excluído e as 2 categorias vinculadas deixam de pertencer a ele. As categorias continuam cadastradas. Esta ação não pode ser desfeita.',
    )
    expect(api.confirmation.value?.confirmLabel).toBe('Excluir')
    expect(remove).not.toHaveBeenCalled()

    await api.confirm()

    expect(remove).toHaveBeenCalledWith(GROUP.id)
    expect(api.confirmOpen.value).toBe(false)
    expect(api.notice.value).toBe('Bebidas foi excluído.')
    expect(api.removals.value).toBe(1)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it.each([
    [0, 'O grupo será excluído. Esta ação não pode ser desfeita.'],
    [
      1,
      'O grupo será excluído e a 1 categoria vinculada deixa de pertencer a ele. As categorias continuam cadastradas. Esta ação não pode ser desfeita.',
    ],
  ])('words the confirmation for %s linked categories', (count, body) => {
    // case 39
    const { api } = setup()

    api.request({ kind: 'delete' }, { ...GROUP, category_count: count })

    expect(api.confirmation.value?.body).toBe(body)
  })

  it('only explains a group with items: no call, with a way to its items', () => {
    // case 40
    const remove = vi.spyOn(inventoryService, 'deleteGroup')
    const { api } = setup()

    api.request({ kind: 'delete' }, { ...GROUP, item_count: 42 })

    expect(api.confirmOpen.value).toBe(false)
    expect(api.explanation.value?.title).toBe('Não é possível excluir Bebidas')
    expect(api.explanation.value?.body).toBe('Este grupo tem 42 insumos. Mova os insumos para outro grupo e tente novamente.')
    expect(api.explanation.value?.action).toEqual({
      label: 'Ver insumos do grupo',
      to: { name: 'estoque-visao-geral', query: { grupo: GROUP.id } },
    })
    expect(remove).not.toHaveBeenCalled()

    api.closeExplanation()
    api.request({ kind: 'delete' }, { ...GROUP, item_count: 1 })
    expect(api.explanation.value?.body).toBe('Este grupo tem 1 insumo. Mova o insumo para outro grupo e tente novamente.')
  })

  it('swaps to the explanation with the API text on GROUP_IN_USE', async () => {
    // case 41
    const message = 'Este grupo tem 3 insumos. Mova os insumos para outro grupo e tente novamente.'
    vi.spyOn(inventoryService, 'deleteGroup').mockRejectedValue(apiError(409, 'GROUP_IN_USE', message))
    const { api, invalidate } = setup()
    api.request({ kind: 'delete' }, GROUP)

    await api.confirm()

    expect(api.confirmOpen.value).toBe(false)
    expect(api.explanation.value?.body).toBe(message)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('notices a gone group and a locked system group', async () => {
    // case 42
    const remove = vi.spyOn(inventoryService, 'deleteGroup')
    const { api, invalidate } = setup()

    remove.mockRejectedValueOnce(apiError(404, 'GROUP_NOT_FOUND', 'Grupo não encontrado.'))
    api.request({ kind: 'delete' }, GROUP)
    await api.confirm()
    expect(api.notice.value).toBe('Este grupo não existe mais. A lista foi atualizada.')
    expect(api.noticeTone.value).toBe('success')
    expect(api.confirmOpen.value).toBe(false)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })

    invalidate.mockClear()
    remove.mockRejectedValueOnce(apiError(409, 'GROUP_SYSTEM_LOCKED', 'O grupo Produção é mantido pelo sistema e não pode ser alterado.'))
    api.request({ kind: 'delete' }, GROUP)
    await api.confirm()
    expect(api.notice.value).toBe('O grupo Produção é mantido pelo sistema e não pode ser alterado.')
    expect(api.noticeTone.value).toBe('danger')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('keeps the confirmation open with the error on a network failure or 403', async () => {
    vi.spyOn(inventoryService, 'deleteGroup').mockRejectedValue(apiError(403, 'FORBIDDEN_ROLE', 'Sem permissão.'))
    const { api } = setup()
    api.request({ kind: 'delete' }, GROUP)

    await api.confirm()

    expect(api.confirmOpen.value).toBe(true)
    expect(api.dialogError.value).toBe('Sem permissão.')
  })

  it('disables the menus while an action runs', async () => {
    // case 43
    let finish!: () => void
    vi.spyOn(inventoryService, 'deleteGroup').mockReturnValue(new Promise<void>((resolve) => (finish = resolve)))
    const { api } = setup()
    api.request({ kind: 'delete' }, GROUP)

    const running = api.confirm()
    await flushPromises()
    expect(api.busy.value).toBe(true)

    finish()
    await running
    expect(api.busy.value).toBe(false)
  })
})
