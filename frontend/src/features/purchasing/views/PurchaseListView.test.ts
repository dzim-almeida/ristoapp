import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { LIST_ID, purchaseListDetail, purchaseListItem } from '../purchase.fixtures'
import { purchaseService } from '../service'
import PurchaseListView from './PurchaseListView.vue'

let wrapper: VueWrapper | undefined
let router: Router
let get: ReturnType<typeof vi.spyOn>

async function mountView() {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras/listas', name: 'compras-listas', component: { render: () => null } },
      { path: '/compras/listas/:listId', name: 'compras-listas-lista', component: PurchaseListView, props: true },
      { path: '/compras/listas/:listId/editar', name: 'compras-listas-editar', component: { render: () => null } },
      { path: '/compras/nova', name: 'compras-nova', component: { render: () => null } },
      { path: '/compras/:purchaseId', name: 'compras-compra', component: { render: () => null } },
    ],
  })
  await router.push(`/compras/listas/${LIST_ID}`)
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RouterView)) })
  wrapper = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

beforeEach(() => {
  get = vi.spyOn(purchaseService, 'getPurchaseList').mockResolvedValue(purchaseListDetail({ due_today: true }))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

const button = (label: string) => wrapper!.findAll('button').find((each) => each.text() === label)!

describe('PurchaseListView (Purchasing 15 §9.7)', () => {
  it('shows the name, the "Ativa" badge, the frequency and the next dates', async () => {
    // case 28
    await mountView()

    expect(get).toHaveBeenCalledWith(LIST_ID)
    expect(wrapper!.get('h1').text()).toBe('Hortifrúti da semana')
    const header = wrapper!.get('header').text()
    expect(header).toContain('Ativa')
    expect(header).toContain('Semanal · Seg, Qua e Sáb')
    expect(header).toContain('Próxima compra: hoje, seg 21/12 · depois qua 23/12')
  })

  it('shows only the frequency and the "Inativa" badge for an inactive list, with "Fazer compra" enabled', async () => {
    // case 29
    get.mockResolvedValue(purchaseListDetail({ status: 'inactive', next_dates: [], due_today: false }))

    await mountView()

    const header = wrapper!.get('header').text()
    expect(header).toContain('Inativa')
    expect(header).toContain('Semanal · Seg, Qua e Sáb')
    expect(header).not.toContain('Próxima compra')
    expect(button('Fazer compra').attributes('disabled')).toBeUndefined()
  })

  it('"Editar lista" goes to compras-listas-editar and "Fazer compra" to compras-nova with ?lista', async () => {
    // case 30
    await mountView()

    await button('Editar lista').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-listas-editar')

    await router.push(`/compras/listas/${LIST_ID}`)
    await flushPromises()
    await button('Fazer compra').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-nova')
    expect(router.currentRoute.value.query).toEqual({ lista: LIST_ID })
  })

  it('disables "Fazer compra" with the visible hint when every item is inactive', async () => {
    // case 31
    get.mockResolvedValue(purchaseListDetail({ items: [purchaseListItem({ problem: 'item_inactive' })] }))

    await mountView()

    expect(button('Fazer compra').attributes('disabled')).toBeDefined()
    expect(wrapper!.get('[data-part="make-purchase-hint"]').text()).toBe('Todos os insumos desta lista estão inativos.')
  })

  it('shows the summary: description, last purchase and who updated it', async () => {
    // case 32
    get.mockResolvedValue(purchaseListDetail({ description: 'Compra de hortaliças' }))
    await mountView()

    let text = wrapper!.text()
    expect(text).toContain('Compra de hortaliças')
    expect(text).toContain('CP-0041')
    expect(text).toContain('Concluída · 12/12/2026')
    expect(text).toContain('18/12/2026')
    expect(text).toContain('por Marina Lopes')
    wrapper!.unmount()

    get.mockResolvedValue(purchaseListDetail({ description: null, last_purchase: null }))
    await mountView()
    text = wrapper!.text()
    expect(text).toContain('Sem descrição')
    expect(text).toContain('Nenhuma compra feita com esta lista')
  })

  it('shows "Lista de compra não encontrada" with the way back, and "Tentar novamente" on another error', async () => {
    // case 33
    get.mockRejectedValue(new ApiError(404, 'PURCHASE_LIST_NOT_FOUND', 'Lista de compra não encontrada.'))
    await mountView()

    expect(wrapper!.text()).toContain('Lista de compra não encontrada')
    await button('Voltar para Listas de compra').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-listas')
    wrapper!.unmount()

    get.mockRejectedValue(new ApiError(500, 'INTERNAL_ERROR', 'Erro inesperado.'))
    await mountView()
    expect(wrapper!.text()).toContain('Erro inesperado.')
    expect(button('Tentar novamente')).toBeDefined()
  })
})
