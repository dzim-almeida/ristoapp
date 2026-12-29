import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { purchasingKeys } from '../constants'
import { supplierService } from '../service'
import type { Supplier, SupplierEditValues } from '../types'
import { toEditValues } from '../utils'
import { useSaveSupplier } from './useSaveSupplier'
import { useSupplierItems } from './useSupplierItems'

const ID = '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f'
const SUPPLIER: Supplier = {
  id: ID,
  name: 'Alvorada',
  description: null,
  is_active: true,
  vendors: [],
  item_count: 0,
  created_at: '2026-09-03T10:00:00.000Z',
  updated_at: '2026-12-15T14:03:11.204Z',
}

function setup() {
  const queryClient = new QueryClient()
  const setData = vi.spyOn(queryClient, 'setQueryData')
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  let api!: ReturnType<typeof useSaveSupplier>
  mount(
    defineComponent({
      setup() {
        api = useSaveSupplier(ref(ID))
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { api, setData, invalidate }
}

const baseline = toEditValues(SUPPLIER)
const typed: SupplierEditValues = { ...baseline, name: 'Alvorada Nova' }

async function failWith(error: ApiError) {
  vi.spyOn(supplierService, 'updateSupplier').mockRejectedValue(error)
  return (await setup().api.save(typed, baseline, SUPPLIER.updated_at)).feedback
}

const INDEX = { link: ['item-a', 'item-b'], set_price: ['item-c'], unlink: ['item-d'] }

async function failWithItems(error: ApiError) {
  vi.spyOn(supplierService, 'updateSupplier').mockRejectedValue(error)
  return (await setup().api.save(typed, baseline, SUPPLIER.updated_at, undefined, INDEX)).feedback
}

afterEach(() => vi.restoreAllMocks())

describe('useSaveSupplier (Purchasing 03 §8.6)', () => {
  it('stores the result in the supplier key, invalidates the purchasing keys and returns no feedback', async () => {
    // case 10
    const update = vi.spyOn(supplierService, 'updateSupplier').mockResolvedValue({ ...SUPPLIER, name: 'Alvorada Nova' })
    const { api, setData, invalidate } = setup()

    const result = await api.save(typed, baseline, SUPPLIER.updated_at)

    expect(result.feedback).toBeNull()
    expect(update).toHaveBeenCalledWith(ID, { expected_updated_at: SUPPLIER.updated_at, name: 'Alvorada Nova' })
    expect(setData).toHaveBeenCalledWith(purchasingKeys.supplier(ID), expect.objectContaining({ name: 'Alvorada Nova' }))
    expect(invalidate).toHaveBeenCalledWith(expect.objectContaining({ queryKey: purchasingKeys.all }))
  })

  it('refetches the links on screen, so a saved link or unlink does not fall back to the old rows', async () => {
    const page = (names: string[]) => ({
      data: names.map((name) => ({ item: { id: name, name }, price: null })),
      meta: { page: 1, page_size: 10, total_items: names.length, total_pages: 1 },
    })
    const list = vi
      .spyOn(supplierService, 'listSupplierItems')
      .mockResolvedValueOnce(page(['Arroz']) as never)
      .mockResolvedValue(page(['Arroz', 'Feijão']) as never)
    vi.spyOn(supplierService, 'updateSupplier').mockResolvedValue(SUPPLIER)
    const queryClient = new QueryClient()
    let api!: ReturnType<typeof useSaveSupplier>
    let items!: ReturnType<typeof useSupplierItems>
    mount(
      defineComponent({
        setup() {
          api = useSaveSupplier(ref(ID))
          items = useSupplierItems(ref(ID), ref(1))
          return () => null
        },
      }),
      { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
    )
    await vi.waitFor(() => expect(items.data.value?.data).toHaveLength(1))

    await api.save(typed, baseline, SUPPLIER.updated_at)

    expect(list).toHaveBeenCalledTimes(2)
    expect(items.data.value?.data.map((row) => row.item.name)).toEqual(['Arroz', 'Feijão'])
  })

  it('flags SUPPLIER_CHANGED as stale with the message of the server', async () => {
    // case 11
    const feedback = await failWith(new ApiError(409, 'SUPPLIER_CHANGED', 'Este fornecedor foi alterado por outra pessoa.'))

    expect(feedback).toMatchObject({ stale: true, alert: 'Este fornecedor foi alterado por outra pessoa.' })
  })

  it('flags VENDOR_NOT_FOUND as stale', async () => {
    // case 12
    const feedback = await failWith(new ApiError(404, 'VENDOR_NOT_FOUND', 'Vendedor não encontrado.', { 'vendors.1.id': 'Vendedor não encontrado.' }))

    expect(feedback?.stale).toBe(true)
  })

  it('flags SUPPLIER_NOT_FOUND', async () => {
    // case 13
    expect((await failWith(new ApiError(404, 'SUPPLIER_NOT_FOUND', 'Fornecedor não encontrado.')))?.notFound).toBe(true)
  })

  it('puts SUPPLIER_ALREADY_EXISTS on the name and focuses it', async () => {
    // case 14
    const feedback = await failWith(new ApiError(409, 'SUPPLIER_ALREADY_EXISTS', 'Já existe um fornecedor com este nome.', { name: 'Já existe um fornecedor com este nome.' }))

    expect(feedback).toMatchObject({ fields: { name: 'Já existe um fornecedor com este nome.' }, focus: 'name', alert: null })
  })

  it('puts SUPPLIER_INACTIVE with field is_active on the situation', async () => {
    // case 15
    const feedback = await failWith(
      new ApiError(409, 'SUPPLIER_INACTIVE', 'Este fornecedor está inativo.', { is_active: 'Este fornecedor está inativo.' }),
    )

    expect(feedback?.fields.is_active).toBe('Este fornecedor está inativo.')
  })

  it('maps a vendor phone validation error to the line key', async () => {
    // case 16
    const feedback = await failWith(new ApiError(422, 'VALIDATION_ERROR', 'Dados inválidos.', { 'vendors.0.phone': 'Telefone inválido. Informe DDD e número.' }))

    expect(feedback?.fields['vendors[0].phone']).toBe('Telefone inválido. Informe DDD e número.')
  })

  it('shows an alert for FORBIDDEN_ROLE and for a network error', async () => {
    // case 17
    expect((await failWith(new ApiError(403, 'FORBIDDEN_ROLE', 'Sem permissão.')))?.alert).toBe('Sem permissão.')
    expect((await failWith(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão com o servidor.')))?.alert).toBe('Sem conexão com o servidor.')
  })
})

describe('useSaveSupplier: errors of the items block (Purchasing 04 §8.7)', () => {
  it('puts ITEM_SUPPLIER_LIMIT_REACHED on the item of the row and keeps no general alert', async () => {
    // case 47
    const feedback = await failWithItems(
      new ApiError(409, 'ITEM_SUPPLIER_LIMIT_REACHED', 'Limite de 20 fornecedores por insumo atingido.', {
        'items.link.1.item_id': 'Limite de 20 fornecedores por insumo atingido.',
      }),
    )

    expect(feedback?.itemErrors).toEqual({ 'item-b': 'Limite de 20 fornecedores por insumo atingido.' })
    expect(feedback?.alert).toBeNull()
    expect(feedback?.stale).toBe(false)
  })

  it('maps SUPPLIER_ITEM_NOT_FOUND of set_price and of unlink to the right item', async () => {
    // case 48
    const setPrice = await failWithItems(
      new ApiError(404, 'SUPPLIER_ITEM_NOT_FOUND', 'Este insumo não está vinculado ao fornecedor.', {
        'items.set_price.0.item_id': 'Este insumo não está vinculado ao fornecedor.',
      }),
    )
    const unlink = await failWithItems(
      new ApiError(404, 'SUPPLIER_ITEM_NOT_FOUND', 'Este insumo não está vinculado ao fornecedor.', {
        'items.unlink.0.item_id': 'Este insumo não está vinculado ao fornecedor.',
      }),
    )

    expect(Object.keys(setPrice!.itemErrors)).toEqual(['item-c'])
    expect(Object.keys(unlink!.itemErrors)).toEqual(['item-d'])
  })
})
