import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { inventoryService } from '../service'
import type { Item, ItemListEntry } from '../types'
import { useItemStatusActions } from './useItemStatusActions'

const ITEM: ItemListEntry = {
  id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  name: 'Milho em conserva',
  sku: null,
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Secos', is_active: true },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'kg',
  stock: '12.000',
  min_stock: '5.000',
  stock_level: 'ideal',
  average_cost: '10.7500',
  stock_value: '129.00',
  is_active: true,
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  last_counted_at: null,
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
  let api!: ReturnType<typeof useItemStatusActions>
  mount(
    defineComponent({
      setup() {
        api = useItemStatusActions()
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

describe('useItemStatusActions', () => {
  it('asks for confirmation before deactivating', () => {
    // case 36
    const setStatus = vi.spyOn(inventoryService, 'setItemStatus')
    const { api } = setup()

    api.request({ kind: 'deactivate' }, ITEM)

    expect(api.confirmOpen.value).toBe(true)
    expect(api.confirmation.value).toEqual({
      title: 'Inativar Milho em conserva?',
      body: 'O insumo sai da lista padrão e não recebe novos lançamentos. O saldo e o histórico são mantidos.',
      confirmLabel: 'Inativar',
      tone: 'danger',
    })
    expect(setStatus).not.toHaveBeenCalled()
  })

  it('deactivates on confirm, announces and reloads the inventory queries', async () => {
    // case 37
    const setStatus = vi.spyOn(inventoryService, 'setItemStatus').mockResolvedValue({} as Item)
    const { api, invalidate } = setup()

    api.request({ kind: 'deactivate' }, ITEM)
    await api.confirm()

    expect(setStatus).toHaveBeenCalledWith(ITEM.id, false)
    expect(api.confirmOpen.value).toBe(false)
    expect(api.notice.value).toBe('Milho em conserva foi inativado.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('reactivates without confirmation', async () => {
    // case 38
    const setStatus = vi.spyOn(inventoryService, 'setItemStatus').mockResolvedValue({} as Item)
    const { api } = setup()

    api.request({ kind: 'reactivate' }, { ...ITEM, is_active: false })
    await flushPromises()

    expect(api.confirmOpen.value).toBe(false)
    expect(setStatus).toHaveBeenCalledWith(ITEM.id, true)
    expect(api.notice.value).toBe('Milho em conserva foi reativado.')
  })

  it('closes the dialog and reloads when the item is gone', async () => {
    // case 39
    vi.spyOn(inventoryService, 'setItemStatus').mockRejectedValue(apiError(404, 'ITEM_NOT_FOUND', 'Insumo não encontrado.'))
    const { api, invalidate } = setup()

    api.request({ kind: 'deactivate' }, ITEM)
    await api.confirm()

    expect(api.confirmOpen.value).toBe(false)
    expect(api.notice.value).toBe('Este insumo não existe mais. A lista foi atualizada.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('shows the API message inside the dialog on any other error', async () => {
    // case 40
    const message = 'Operação não autorizada para o seu perfil de acesso.'
    vi.spyOn(inventoryService, 'setItemStatus').mockRejectedValue(apiError(403, 'FORBIDDEN_ROLE', message))
    const { api } = setup()

    api.request({ kind: 'deactivate' }, ITEM)
    await api.confirm()

    expect(api.confirmOpen.value).toBe(true)
    expect(api.dialogError.value).toBe(message)
  })

  it('is busy while an action runs and ignores another request', async () => {
    // case 41
    let finish!: (item: Item) => void
    const setStatus = vi
      .spyOn(inventoryService, 'setItemStatus')
      .mockReturnValue(new Promise<Item>((resolve) => (finish = resolve)))
    const { api } = setup()

    api.request({ kind: 'reactivate' }, ITEM)
    await flushPromises()
    expect(api.busy.value).toBe(true)
    api.request({ kind: 'deactivate' }, ITEM)
    expect(api.confirmOpen.value).toBe(false)

    finish({} as Item)
    await flushPromises()
    expect(api.busy.value).toBe(false)
    expect(setStatus).toHaveBeenCalledTimes(1)
  })
})
