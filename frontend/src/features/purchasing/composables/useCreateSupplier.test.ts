import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { ApiError } from '@/shared/api/errors'

import { purchasingKeys } from '../constants'
import { supplierService } from '../service'
import type { Supplier, SupplierFormValues } from '../types'
import { toFormField } from '../utils'
import { useCreateSupplier } from './useCreateSupplier'

const SUPPLIER: Supplier = {
  id: '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Distribuidora Alvorada',
  description: null,
  is_active: true,
  vendors: [],
  item_count: 0,
  created_at: '2026-12-15T14:03:11.204Z',
  updated_at: '2026-12-15T14:03:11.204Z',
}

const VALUES: SupplierFormValues = {
  name: 'Distribuidora Alvorada',
  description: '',
  vendors: [{ key: 'k1', id: null, name: 'Mariana Souza', phone: '(11) 98765-4321', is_primary: true }],
}

function setup() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/compras/fornecedores/:supplierId', name: 'compras-fornecedor', component: { render: () => null } }],
  })
  const queryClient = new QueryClient()
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  const created = vi.fn()
  let api!: ReturnType<typeof useCreateSupplier>
  mount(
    defineComponent({
      setup() {
        api = useCreateSupplier(created)
        return () => null
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  return { api, router, invalidate, created }
}

afterEach(() => vi.restoreAllMocks())

describe('useCreateSupplier (Purchasing 02 §8.3)', () => {
  it('sends the payload, invalidates the purchasing keys and opens the edit screen with the notice flag', async () => {
    // case 7
    const create = vi.spyOn(supplierService, 'createSupplier').mockResolvedValue(SUPPLIER)
    const { api, router, invalidate, created } = setup()
    const push = vi.spyOn(router, 'push')

    const feedback = await api.submit(VALUES)
    await flushPromises()

    expect(feedback).toBeNull()
    expect(create).toHaveBeenCalledWith({
      name: 'Distribuidora Alvorada',
      vendors: [{ name: 'Mariana Souza', phone: '11987654321', is_primary: true }],
    })
    expect(invalidate).toHaveBeenCalledWith(expect.objectContaining({ queryKey: purchasingKeys.all }))
    expect(created).toHaveBeenCalled()
    expect(router.currentRoute.value.params.supplierId).toBe(SUPPLIER.id)
    expect(push).toHaveBeenCalledWith({ name: 'compras-fornecedor', params: { supplierId: SUPPLIER.id }, state: { created: true } })
  })

  it('puts the server message on the name and focuses it when the name already exists', async () => {
    // case 8
    vi.spyOn(supplierService, 'createSupplier').mockRejectedValue(
      new ApiError(409, 'SUPPLIER_ALREADY_EXISTS', 'Já existe um fornecedor com este nome.', { name: 'Já existe um fornecedor com este nome.' }),
    )

    const feedback = await setup().api.submit(VALUES)

    expect(feedback).toEqual({ alert: null, fields: { name: 'Já existe um fornecedor com este nome.' }, focus: 'name' })
  })

  it('maps a validation error of a vendor phone to the line key', async () => {
    // case 9
    vi.spyOn(supplierService, 'createSupplier').mockRejectedValue(
      new ApiError(422, 'VALIDATION_ERROR', 'Dados inválidos.', { 'vendors.1.phone': 'Telefone inválido. Informe DDD e número.' }),
    )

    const feedback = await setup().api.submit(VALUES)

    expect(feedback?.fields['vendors[1].phone']).toBe('Telefone inválido. Informe DDD e número.')
    expect(feedback?.focus).toBe('vendors[1].phone')
    expect(feedback?.alert).toBeNull()
  })

  it('shows an alert for FORBIDDEN_ROLE and for a network error', async () => {
    // case 10
    const create = vi.spyOn(supplierService, 'createSupplier')
    const { api } = setup()

    create.mockRejectedValueOnce(new ApiError(403, 'FORBIDDEN_ROLE', 'Você não tem permissão para esta ação.'))
    expect((await api.submit(VALUES))?.alert).toBe('Você não tem permissão para esta ação.')
    create.mockRejectedValueOnce(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão com o servidor.'))
    expect((await api.submit(VALUES))?.alert).toBe('Sem conexão com o servidor.')
  })

  it('translates the API paths with toFormField', () => {
    // case 11
    expect(toFormField('vendors.0.name')).toBe('vendors[0].name')
    expect(toFormField('description')).toBe('description')
    expect(toFormField('vendors')).toBe('vendors')
    expect(toFormField('is_active')).toBeNull()
  })
})
