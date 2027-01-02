import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { Item, ItemSupplier } from '../types'
import { useItemSupplierActions } from './useItemSupplierActions'

const ITEM = { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Milho em conserva', unit: 'kg' } as Item
const SUPPLIER = '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b'
const ROW: ItemSupplier = {
  price: '24.5000',
  price_updated_at: '2026-12-12T13:00:00Z',
  price_source: 'entry',
  supplier: { id: SUPPLIER, name: 'Hortifrúti São José', is_active: true },
  primary_vendor_name: 'Rafael Souza',
  unit: 'kg',
  linked_at: '2026-12-01T10:00:00Z',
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

function setup(role: 'admin' | 'cook' = 'admin') {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { template: '<i/>' } }, { path: '/negado', name: 'forbidden', component: { template: '<i/>' } }] })
  const replace = vi.spyOn(router, 'replace')
  const auth = useAuthStore()
  auth.setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
  vi.spyOn(auth, 'refresh').mockResolvedValue(undefined as never)
  let api!: ReturnType<typeof useItemSupplierActions>
  mount(
    defineComponent({
      setup() {
        api = useItemSupplierActions()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }], router] } },
  )
  const reloaded = () => invalidate.mock.calls.some(([filters]) => JSON.stringify((filters as { queryKey?: unknown } | undefined)?.queryKey) === JSON.stringify(inventoryKeys.itemSuppliers(ITEM.id)))
  return { api, reloaded, replace }
}

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => vi.restoreAllMocks())

describe('useItemSupplierActions', () => {
  it('17: links, reads the list again and says so', async () => {
    const link = vi.spyOn(inventoryService, 'linkSupplier').mockResolvedValue()
    const { api, reloaded } = setup()
    expect(await api.link(ITEM, SUPPLIER, '24.5000')).toEqual({ outcome: { notice: 'Fornecedor vinculado.', tone: 'success' } })
    expect(link).toHaveBeenCalledWith(SUPPLIER, ITEM.id, '24.5000')
    expect(reloaded()).toBe(true)
  })

  it('18: a link made by someone else reads the list and says so', async () => {
    vi.spyOn(inventoryService, 'linkSupplier').mockRejectedValue(apiError(409, 'SUPPLIER_ITEM_ALREADY_LINKED', 'x'))
    const { api, reloaded } = setup()
    expect(await api.link(ITEM, SUPPLIER, null)).toEqual({ outcome: { notice: 'Este fornecedor já está vinculado ao insumo.', tone: 'danger' } })
    expect(reloaded()).toBe(true)
  })

  it('19: an inactive supplier keeps the dialog open with the server message', async () => {
    vi.spyOn(inventoryService, 'linkSupplier').mockRejectedValue(apiError(409, 'SUPPLIER_INACTIVE', 'Este fornecedor está inativo. Reative-o antes de continuar.'))
    const { api } = setup()
    expect(await api.link(ITEM, SUPPLIER, null)).toEqual({ error: 'Este fornecedor está inativo. Reative-o antes de continuar.', dropSupplier: true })
  })

  it('20: a supplier that is gone reads the list', async () => {
    vi.spyOn(inventoryService, 'linkSupplier').mockRejectedValue(apiError(404, 'SUPPLIER_NOT_FOUND', 'x'))
    const { api, reloaded } = setup()
    expect(await api.link(ITEM, SUPPLIER, null)).toEqual({ outcome: { notice: 'Este fornecedor não existe mais.', tone: 'danger' } })
    expect(reloaded()).toBe(true)
  })

  it('21: the limit reached reads the list with the server message', async () => {
    vi.spyOn(inventoryService, 'linkSupplier').mockRejectedValue(apiError(409, 'ITEM_SUPPLIER_LIMIT_REACHED', 'Limite de 20 fornecedores por insumo atingido.'))
    const { api, reloaded } = setup()
    expect(await api.link(ITEM, SUPPLIER, null)).toEqual({ outcome: { notice: 'Limite de 20 fornecedores por insumo atingido.', tone: 'danger' } })
    expect(reloaded()).toBe(true)
  })

  it.each(['ITEM_INACTIVE', 'SEMI_PREPARED_SUPPLIER_NOT_ALLOWED'])('22: %s reads the item and the list', async (code) => {
    vi.spyOn(inventoryService, 'linkSupplier').mockRejectedValue(apiError(409, code, 'Mensagem do servidor.'))
    const { api, reloaded } = setup()
    expect(await api.link(ITEM, SUPPLIER, null)).toEqual({ outcome: { notice: 'Mensagem do servidor.', tone: 'danger' } })
    expect(reloaded()).toBe(true)
  })

  it('23: a deleted item ends with no notice', async () => {
    vi.spyOn(inventoryService, 'linkSupplier').mockRejectedValue(apiError(404, 'ITEM_NOT_FOUND', 'x'))
    const { api } = setup()
    expect(await api.link(ITEM, SUPPLIER, null)).toEqual({ outcome: null })
  })

  it('24: a refused price comes back under the price', async () => {
    vi.spyOn(inventoryService, 'linkSupplier').mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'Dados inválidos.', 'price'))
    const { api } = setup()
    expect(await api.link(ITEM, SUPPLIER, '1')).toEqual({ fields: { price: 'Dados inválidos.' } })
  })

  it('25: saves the price; a link removed meanwhile says so', async () => {
    const set = vi.spyOn(inventoryService, 'setSupplierPrice').mockResolvedValue()
    const first = setup()
    expect(await first.api.setPrice(ITEM, ROW, null)).toEqual({ outcome: { notice: 'Preço atualizado.', tone: 'success' } })
    expect(set).toHaveBeenCalledWith(SUPPLIER, ITEM.id, null)

    set.mockRejectedValue(apiError(404, 'SUPPLIER_ITEM_NOT_FOUND', 'x'))
    const second = setup()
    expect(await second.api.setPrice(ITEM, ROW, '1')).toEqual({ outcome: { notice: 'Este fornecedor não está mais vinculado ao insumo.', tone: 'danger' } })
    expect(second.reloaded()).toBe(true)
  })

  it('26: asks, confirms and unlinks', async () => {
    const unlink = vi.spyOn(inventoryService, 'unlinkSupplier').mockResolvedValue()
    const { api, reloaded } = setup()
    api.request(ITEM, ROW)
    expect(api.confirmation.value).toEqual({
      title: 'Desvincular Hortifrúti São José?',
      body: 'O insumo deixa de aparecer nas Entradas e nas compras deste fornecedor. O histórico de preços fica guardado.',
      confirmLabel: 'Desvincular',
      tone: 'danger',
    })
    expect(await api.confirm()).toEqual({ notice: 'Fornecedor desvinculado.', tone: 'success' })
    expect(unlink).toHaveBeenCalledWith(SUPPLIER, ITEM.id)
    expect(reloaded()).toBe(true)
    expect(api.confirmation.value).toBeNull()
  })

  it('27: unlinking a link that is gone reads the list and says so', async () => {
    vi.spyOn(inventoryService, 'unlinkSupplier').mockRejectedValue(apiError(404, 'SUPPLIER_ITEM_NOT_FOUND', 'x'))
    const { api, reloaded } = setup()
    api.request(ITEM, ROW)
    expect(await api.confirm()).toEqual({ notice: 'Este fornecedor não está mais vinculado ao insumo.', tone: 'danger' })
    expect(reloaded()).toBe(true)
  })

  it('28: a lost role leaves the screen; a kept role shows the server message', async () => {
    vi.spyOn(inventoryService, 'linkSupplier').mockRejectedValue(apiError(403, 'FORBIDDEN_ROLE', 'Sem acesso.'))
    const lost = setup('cook')
    expect(await lost.api.link(ITEM, SUPPLIER, null)).toEqual({ outcome: null })
    expect(lost.replace).toHaveBeenCalledWith({ name: 'forbidden' })

    const kept = setup('admin')
    expect(await kept.api.link(ITEM, SUPPLIER, null)).toEqual({ error: 'Sem acesso.' })
  })

  it('29: network failure answers a message and does not read the list', async () => {
    vi.spyOn(inventoryService, 'linkSupplier').mockRejectedValue(new Error('network'))
    const { api, reloaded } = setup()
    expect(await api.link(ITEM, SUPPLIER, null)).toEqual({ error: 'Não foi possível salvar. Tente novamente.' })
    expect(reloaded()).toBe(false)
  })

  it('30: a second action while the first runs is not sent', async () => {
    let finish!: () => void
    const link = vi.spyOn(inventoryService, 'linkSupplier').mockImplementation(() => new Promise<void>((resolve) => (finish = resolve)))
    const { api } = setup()
    const first = api.link(ITEM, SUPPLIER, null)
    await flushPromises()
    expect(api.busy.value).toBe(true)
    await api.link(ITEM, SUPPLIER, null)
    finish()
    await first
    expect(link).toHaveBeenCalledTimes(1)
    expect(api.busy.value).toBe(false)
  })
})
