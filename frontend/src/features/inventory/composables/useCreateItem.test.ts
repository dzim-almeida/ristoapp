import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'

import { itemFormDefaults } from '../schemas/item-form.schema'
import { inventoryService } from '../service'
import type { Item, ItemFormValues } from '../types'
import { toFormField, toFeedback, useCreateItem } from './useCreateItem'

const VALUES: ItemFormValues = {
  ...itemFormDefaults(),
  name: 'Milho em conserva',
  groupId: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b',
  categoryId: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  unit: 'kg',
  minStock: '5.000',
  maxStock: '30.000',
  initialQuantity: '0.000',
  initialUnit: { kind: 'unit', unit: 'kg' },
}

function apiError(status: number, code: string, message: string, field: string | null = null, details: { field: string; message: string }[] = []): AxiosError {
  const headers = new AxiosHeaders()
  return new AxiosError(message, 'ERR', undefined, undefined, {
    status,
    statusText: '',
    headers,
    config: { headers },
    data: { success: false, error: { code, message, field, details } },
  })
}

async function setup() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'home', component: { render: () => null } },
      { path: '/acesso-negado', name: 'forbidden', component: { render: () => null } },
    ],
  })
  await router.push('/')
  let api!: ReturnType<typeof useCreateItem>
  mount(
    defineComponent({
      setup() {
        api = useCreateItem()
        return () => null
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  return { api, invalidate, router }
}

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useCreateItem', () => {
  it('sends the payload and reloads the lists later', async () => {
    // case 32
    const item = { id: 'x', name: 'Milho em conserva' } as Item
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue(item)
    const { api, invalidate } = await setup()

    const result = await api.submit(VALUES)

    expect(create).toHaveBeenCalledWith(expect.objectContaining({ name: 'Milho em conserva', unit: 'kg' }))
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'], refetchType: 'none' })
    expect(result).toEqual({ item })
  })

  it('puts a repeated name on the name field', async () => {
    // case 33
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(
      apiError(409, 'ITEM_ALREADY_EXISTS', 'Já existe um insumo com este nome.', 'name'),
    )
    const { api } = await setup()

    const result = await api.submit(VALUES)

    expect(result).toEqual({
      feedback: { alert: null, fields: { name: 'Já existe um insumo com este nome.' }, focus: 'name' },
    })
  })

  it('maps a package field of the API to its row', async () => {
    // case 34
    const message = 'Esta unidade não combina com a unidade de medida do insumo.'
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(apiError(422, 'UNIT_NOT_ALLOWED', message, 'packages.1.factor.unit'))
    const { api } = await setup()

    const result = await api.submit(VALUES)

    expect(result).toEqual({ feedback: { alert: null, fields: { 'packages[1].factorUnit': message }, focus: 'packages[1].factorUnit' } })
  })

  it('maps validation details and focuses the first field on screen', async () => {
    // case 35
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(
      apiError(422, 'VALIDATION_ERROR', 'Verifique os campos destacados.', null, [
        { field: 'max_stock', message: 'O estoque máximo deve ser maior que o mínimo.' },
        { field: 'initial_stock.package_index', message: 'Escolha uma embalagem da lista.' },
      ]),
    )
    const { api } = await setup()

    const result = await api.submit(VALUES)

    expect(result).toEqual({
      feedback: {
        alert: null,
        fields: { maxStock: 'O estoque máximo deve ser maior que o mínimo.', initialUnit: 'Escolha uma embalagem da lista.' },
        focus: 'initialUnit',
      },
    })
  })

  it('reloads the group detail on an inactive or foreign category', async () => {
    // case 36; Inventory 49 · case 29
    const message = 'Esta categoria está inativa. Escolha outra ou reative-a.'
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(apiError(422, 'CATEGORY_INACTIVE', message, 'category_id'))
    const { api, invalidate } = await setup()

    const result = await api.submit(VALUES)

    expect(result).toEqual({ feedback: { alert: null, fields: { categoryId: message }, focus: 'categoryId' } })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory', 'group'] })
  })

  it('puts CATEGORY_NOT_IN_GROUP on the category and reloads the group detail', async () => {
    // Inventory 49 · case 28
    const message = 'A categoria não pertence ao grupo escolhido.'
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(apiError(422, 'CATEGORY_NOT_IN_GROUP', message, 'category_id'))
    const { api, invalidate } = await setup()

    const result = await api.submit(VALUES)

    expect(result).toEqual({ feedback: { alert: null, fields: { categoryId: message }, focus: 'categoryId' } })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory', 'group'] })
  })

  it('puts GROUP_NOT_FOUND on the group and reloads the group lists', async () => {
    // Inventory 49 · case 30
    const message = 'Grupo não encontrado.'
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(apiError(404, 'GROUP_NOT_FOUND', message, 'group_id'))
    const { api, invalidate } = await setup()

    const result = await api.submit(VALUES)

    expect(result).toEqual({ feedback: { alert: null, fields: { groupId: message }, focus: 'groupId' } })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory', 'group-options'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory', 'group-filter-options'] })
  })

  it('shows a network failure in the alert', async () => {
    // case 37
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    const { api } = await setup()

    const result = await api.submit(VALUES)

    expect(result).toMatchObject({ feedback: { fields: {}, focus: null } })
    expect((result as { feedback: { alert: string } }).feedback.alert).toBeTruthy()
  })

  it('revalidates the session on a lost role', async () => {
    // case 38
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(apiError(403, 'FORBIDDEN_ROLE', 'Operação não autorizada para o seu perfil de acesso.'))
    const auth = useAuthStore()
    const refresh = vi.spyOn(auth, 'refresh').mockResolvedValue(undefined as never)
    vi.spyOn(auth, 'hasRole').mockReturnValue(false)
    const { api, router } = await setup()

    const result = await api.submit(VALUES)

    expect(refresh).toHaveBeenCalled()
    expect(result).toBeNull()
    expect(router.currentRoute.value.name).toBe('forbidden')
  })
})

describe('useCreateItem · suppliers (Inventory 58)', () => {
  const SUPPLIERS = [
    { supplierId: '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b', name: 'Hortifrúti São José', vendorName: 'Rafael Souza', price: '24.5000' },
    { supplierId: '7a2d1c63-2d3e-4f40-9b5c-6d7e8f9a0b1c', name: 'Laticínios Boa Vista', vendorName: null, price: null },
  ]

  it('13: sends the suppliers with their prices', async () => {
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ id: 'x', name: 'Milho' } as Item)
    const { api } = await setup()
    await api.submit(VALUES, SUPPLIERS)
    expect(create.mock.calls[0]![0].suppliers).toEqual([
      { supplier_id: SUPPLIERS[0]!.supplierId, price: '24.5000' },
      { supplier_id: SUPPLIERS[1]!.supplierId, price: null },
    ])
  })

  it('14: without suppliers the body is the one of today, without the key', async () => {
    const create = vi.spyOn(inventoryService, 'createItem').mockResolvedValue({ id: 'x', name: 'Milho' } as Item)
    const { api } = await setup()
    await api.submit(VALUES)
    await api.submit(VALUES, [])
    expect(create.mock.calls[0]![0]).not.toHaveProperty('suppliers')
    expect(create.mock.calls[1]![0]).not.toHaveProperty('suppliers')
  })

  it('15, 16 and 17: maps the supplier fields of the API to the form', () => {
    expect(toFormField('suppliers.1.supplier_id')).toBe('suppliers[1].supplierId')
    expect(toFormField('suppliers.0.price')).toBe('suppliers[0].price')
    expect(toFormField('suppliers')).toBe('suppliers')
  })

  it('18: an inactive supplier lands on its row, without a general alert', async () => {
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(
      apiError(409, 'SUPPLIER_INACTIVE', 'Este fornecedor está inativo. Reative-o antes de continuar.', 'suppliers.1.supplier_id', [
        { field: 'suppliers.1.supplier_id', message: 'Este fornecedor está inativo. Reative-o antes de continuar.' },
      ]),
    )
    const { api } = await setup()
    expect(await api.submit(VALUES, SUPPLIERS)).toEqual({
      feedback: {
        alert: null,
        fields: { 'suppliers[1].supplierId': 'Este fornecedor está inativo. Reative-o antes de continuar.' },
        focus: 'suppliers[1].supplierId',
      },
    })
  })

  it('19: the first error follows the screen order: name, then packages, then suppliers', () => {
    const feedback = toFeedback(
      new ApiError(422, 'VALIDATION_ERROR', 'x', {
        'suppliers.0.price': 'a',
        'packages.0.name': 'b',
        'suppliers.1.supplier_id': 'c',
      }),
    )
    expect(feedback.focus).toBe('packages[0].name')
    expect(toFeedback(new ApiError(422, 'VALIDATION_ERROR', 'x', { 'suppliers.1.supplier_id': 'c', 'suppliers.0.price': 'a' })).focus).toBe('suppliers[0].price')
  })
})
