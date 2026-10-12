import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'

import { itemFormDefaults } from '../schemas/item-form.schema'
import { inventoryService } from '../service'
import type { Item, ItemFormValues } from '../types'
import { useCreateItem } from './useCreateItem'

const VALUES: ItemFormValues = {
  ...itemFormDefaults(),
  name: 'Milho em conserva',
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

  it('reloads the category options on an inactive category', async () => {
    // case 36
    const message = 'Esta categoria está inativa. Escolha outra ou reative-a.'
    vi.spyOn(inventoryService, 'createItem').mockRejectedValue(apiError(422, 'CATEGORY_INACTIVE', message, 'category_id'))
    const { api, invalidate } = await setup()

    const result = await api.submit(VALUES)

    expect(result).toEqual({ feedback: { alert: null, fields: { categoryId: message }, focus: 'categoryId' } })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory', 'category-options'] })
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
