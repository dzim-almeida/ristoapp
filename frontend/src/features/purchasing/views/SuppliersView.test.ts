import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { ApiError } from '@/shared/api/errors'

import SupplierFilters from '../components/SupplierFilters.vue'
import { SEARCH_DEBOUNCE_MS } from '../constants'
import { supplierService } from '../service'
import type { Paginated, SupplierListEntry } from '../types'
import SuppliersView from './SuppliersView.vue'

function supplier(index: number, overrides: Partial<SupplierListEntry> = {}): SupplierListEntry {
  return {
    id: `8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5${index}`,
    name: `Fornecedor ${index}`,
    is_active: true,
    primary_vendor: null,
    vendor_count: 0,
    item_count: index,
    updated_at: '2026-12-15T14:03:11.204Z',
    ...overrides,
  }
}

function page(items: SupplierListEntry[], meta: Partial<Paginated<SupplierListEntry>['meta']> = {}): Paginated<SupplierListEntry> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: items.length, total_pages: 1, ...meta } }
}

let wrapper: VueWrapper | undefined
let router: Router

async function mountView(path = '/compras/fornecedores') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras/fornecedores', name: 'compras-fornecedores', component: { render: () => null } },
      { path: '/compras/fornecedores/novo', name: 'compras-fornecedor-novo', component: { render: () => null } },
      { path: '/compras/fornecedores/:supplierId', name: 'compras-fornecedor', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(SuppliersView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

beforeEach(() => setActivePinia(createPinia()))

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

const button = (text: string) => wrapper!.findAll('button').find((b) => b.text() === text)
const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

describe('SuppliersView (Purchasing 01 §9.5)', () => {
  it('shows the title, the subtitle and the button that opens the registration', async () => {
    // case 17
    vi.spyOn(supplierService, 'listSuppliers').mockResolvedValue(page([supplier(1)]))
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Fornecedores')
    expect(wrapper!.text()).toContain('Cadastre fornecedores e vendedores e mantenha o preço dos insumos que cada um vende.')
    await button('Cadastrar fornecedor')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-fornecedor-novo')
  })

  it('searches into the URL after the pause and "Limpar busca" removes the parameter', async () => {
    // case 18
    const list = vi.spyOn(supplierService, 'listSuppliers').mockResolvedValue(page([supplier(1)]))
    await mountView()

    await wrapper!.get('input[type="search"]').setValue('alvorada')
    await wait(SEARCH_DEBOUNCE_MS + 50)
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ busca: 'alvorada' })
    expect(list).toHaveBeenLastCalledWith({ search: 'alvorada', status: 'all', page: 1 })

    await wrapper!.get('button[aria-label="Limpar busca"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('writes the chosen situation into the URL and goes back to page 1', async () => {
    // case 19
    const list = vi.spyOn(supplierService, 'listSuppliers').mockResolvedValue(page([supplier(1)], { page: 2, total_pages: 3, total_items: 50 }))
    await mountView('/compras/fornecedores?pagina=2')

    wrapper!.getComponent(SupplierFilters).vm.$emit('update:status', 'inactive')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ situacao: 'inativos' })
    expect(list).toHaveBeenLastCalledWith({ search: '', status: 'inactive', page: 1 })
    expect(wrapper!.getComponent(SupplierFilters).props('status')).toBe('inactive')
  })

  it('goes back to the last page when the page asked is past the end', async () => {
    // case 20
    vi.spyOn(supplierService, 'listSuppliers').mockResolvedValue(page([], { page: 5, total_items: 40, total_pages: 2 }))

    await mountView('/compras/fornecedores?pagina=5')

    expect(router.currentRoute.value.query).toEqual({ pagina: '2' })
  })

  it('opens the edit route from the menu "Editar fornecedor"', async () => {
    // case 21
    vi.spyOn(supplierService, 'listSuppliers').mockResolvedValue(page([supplier(1)]))
    await mountView()

    await wrapper!.get('button[aria-label="Ações para Fornecedor 1"]').trigger('click')
    await flushPromises()
    const item = Array.from(document.body.querySelectorAll('[role="menuitem"]')).find((node) => node.textContent?.includes('Editar fornecedor'))!
    ;(item as HTMLElement).click()
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('compras-fornecedor')
    expect(router.currentRoute.value.params.supplierId).toBe(supplier(1).id)
  })

  it('shows the message of the server when the API answers FORBIDDEN_ROLE', async () => {
    // case 22
    const forbidden = new ApiError(403, 'FORBIDDEN_ROLE', 'Você não tem permissão para esta ação.')
    vi.spyOn(supplierService, 'listSuppliers').mockRejectedValue(forbidden)

    await mountView()

    expect(wrapper!.text()).toContain('Você não tem permissão para esta ação.')
    expect(button('Tentar novamente')).toBeTruthy()
  })
})
