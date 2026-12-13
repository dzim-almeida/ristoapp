import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { inventoryService } from '../service'
import type { Item } from '../types'
import BaseUnitChangeView from './BaseUnitChangeView.vue'

const ITEM: Item = {
  id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
  name: 'Milho em conserva',
  sku: null,
  description: null,
  category: { id: 'd23fab43-c70f-473b-ac39-629e6694bb38', name: 'Secos', is_active: true },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'kg',
  base_unit: 'g',
  min_stock: '5.000',
  max_stock: '30.000',
  stock: '12.000',
  stock_level: 'ideal',
  average_cost: '10.7500',
  last_purchase_cost: '10.7500',
  stock_value: '129.00',
  is_active: true,
  is_newly_created: true,
  last_counted_at: null,
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  packages: [
    { id: '11111111-1111-4111-8111-111111111111', name: 'Lata', factor: '1200.0000', factor_display: '1.200', is_active: true, in_use: true },
  ],
  created_at: '2026-10-08T17:00:37Z',
  updated_at: '2026-10-08T17:00:37Z',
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

let wrapper: VueWrapper | undefined
let router: Router

async function mountView() {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'stockist' },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId/unidade-base', name: 'estoque-insumo-unidade-base', component: { render: () => null } },
    ],
  })
  await router.push(`/estoque/insumos/${ITEM.id}/unidade-base`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(BaseUnitChangeView, { itemId: ITEM.id })) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const select = (placeholder: string) =>
  wrapper!.findAllComponents(BaseSelect).find((component) => component.props('placeholder') === placeholder)!

async function typeDecimal(name: string, text: string) {
  const input = wrapper!.get(`input[name="${name}"]`)
  await input.trigger('focus')
  ;(input.element as HTMLInputElement).value = text
  await input.trigger('input')
  await flushPromises()
}

async function fillValid() {
  select('Escolha a unidade').vm.$emit('update:modelValue', 'un')
  await flushPromises()
  await typeDecimal('initialQuantity', '0')
  await typeDecimal('minStock', '10')
  await typeDecimal('maxStock', '60')
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(inventoryService, 'getItem').mockResolvedValue(ITEM)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('BaseUnitChangeView', () => {
  it('explains the effect and offers only the other quantities, without packages', async () => {
    // case 36
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Trocar unidade base')
    expect(wrapper!.text()).toContain('Milho em conserva · hoje em Gramas (g)')
    expect(wrapper!.text()).toContain('O estoque inicial atual (12 kg) será estornado')
    expect(select('Escolha a unidade').props('options').map((option: { label: string }) => option.label)).toEqual([
      'Litro (L)',
      'Mililitro (ml)',
      'Unidade (un)',
    ])
    expect(wrapper!.findAll('[data-part="package-row"]')).toHaveLength(0)
  })

  it('sends the change and goes back to the detail with the notice', async () => {
    // case 37
    const change = vi.spyOn(inventoryService, 'changeBaseUnit').mockResolvedValue({ ...ITEM, unit: 'un', base_unit: 'un' })
    await mountView()
    await fillValid()

    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(change).toHaveBeenCalledWith(ITEM.id, {
      unit: 'un',
      min_stock: '10.000',
      max_stock: '60.000',
      packages: [],
      initial_stock: { quantity: '0.000', unit: 'un' },
    })
    expect(router.currentRoute.value.name).toBe('estoque-insumo')
    expect(router.options.history.state.inventoryNotice).toBe('Unidade base de Milho em conserva trocada para Unidades (un).')
  })

  it('stops with the API message when the item got movements meanwhile', async () => {
    // case 38
    vi.spyOn(inventoryService, 'changeBaseUnit').mockRejectedValue(
      apiError(409, 'ITEM_NOT_NEWLY_CREATED', 'Este insumo já tem movimentações. Ele só pode ser inativado.'),
    )
    await mountView()
    await fillValid()

    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper!.text()).toContain('Este insumo já tem movimentações. Ele só pode ser inativado.')
    expect(wrapper!.find('form').exists()).toBe(false)
    expect(wrapper!.findAll('button').some((button) => button.text() === 'Voltar para o insumo')).toBe(true)
  })

  it('shows the alert without the form for an item with movements', async () => {
    // case 39
    vi.mocked(inventoryService.getItem).mockResolvedValue({ ...ITEM, is_newly_created: false })
    await mountView()

    expect(wrapper!.text()).toContain('Este insumo já tem movimentações. Ele só pode ser inativado.')
    expect(wrapper!.find('form').exists()).toBe(false)
  })
})
