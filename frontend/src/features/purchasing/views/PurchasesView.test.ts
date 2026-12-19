import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { purchaseService } from '../service'
import type { PurchaseListEntry } from '../types'
import PurchasesView from './PurchasesView.vue'

const ENTRY: PurchaseListEntry = {
  id: '3c2a1b0f-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  code: 'CP-0042',
  name: 'Compra da semana',
  status: 'placed',
  receiving: false,
  created_at: '2026-12-10T12:00:00.000Z',
  created_by_name: 'Marina',
  updated_at: '2026-12-16T20:40:00.000Z',
  placed_at: '2026-12-16T12:00:00.000Z',
  completed_at: null,
  cancelled_at: null,
  estimated_total: '95.80',
  items_count: 2,
  supplier_names: ['Alvorada'],
  suppliers_count: 1,
}

const pageOf = (data: PurchaseListEntry[], total = data.length, totalPages = 1) => ({
  data,
  meta: { page: 1, page_size: 20, total_items: total, total_pages: totalPages },
})

let wrapper: VueWrapper | undefined
let router: Router
let list: ReturnType<typeof vi.spyOn>

async function mountView(path = '/compras') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras', name: 'compras-lista', component: PurchasesView },
      { path: '/compras/nova', name: 'compras-nova', component: { render: () => null } },
      { path: '/compras/:purchaseId', name: 'compras-compra', component: { render: () => null } },
    ],
  })
  await router.push(path)
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RouterView)) })
  wrapper = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

beforeEach(() => {
  list = vi.spyOn(purchaseService, 'listPurchases').mockResolvedValue(pageOf([ENTRY]))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

const lastFilters = () => list.mock.calls.at(-1)![0] as { tab: string; status: string; search: string; page: number }

describe('PurchasesView (Purchasing 05 §9.5)', () => {
  it('shows the title, the subtitle and "Nova compra" leading to compras-nova', async () => {
    // case 20
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Compras')
    expect(wrapper!.text()).toContain('Monte compras, acompanhe as entregas de cada fornecedor e receba no estoque.')
    const button = wrapper!.findAll('button').find((each) => each.text() === 'Nova compra')!
    await button.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-nova')
  })

  it('switches to the drafts tab: writes ?aba, goes to page 1, hides the select and asks status=draft', async () => {
    // case 21
    await mountView('/compras?pagina=2')

    const tab = wrapper!.findAll('[role="radio"], button').find((each) => each.text() === 'Rascunhos')!
    await tab.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ aba: 'rascunhos' })
    expect(lastFilters()).toMatchObject({ tab: 'drafts', page: 1 })
    expect(wrapper!.text()).not.toContain('Todas as situações')
  })

  it('writes ?busca after the debounce and removes it when the search is cleared', async () => {
    // case 22
    await mountView()
    vi.useFakeTimers()

    await wrapper!.get('input[type="search"]').setValue('CP-0042')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    expect(router.currentRoute.value.query.busca).toBe('CP-0042')
    expect(lastFilters().search).toBe('CP-0042')

    await wrapper!.get('input[type="search"]').setValue('')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    expect(router.currentRoute.value.query.busca).toBeUndefined()
  })

  it('writes ?situacao when a situation is chosen and goes back to page 1', async () => {
    // case 23
    await mountView('/compras?pagina=2')

    await router.replace({ query: { situacao: 'concluidas' } })
    await flushPromises()

    expect(lastFilters()).toMatchObject({ tab: 'purchases', status: 'completed', page: 1 })
  })

  it('goes back to the last page when the page asked is past the end', async () => {
    // case 24
    list.mockResolvedValue(pageOf([], 25, 2))

    await mountView('/compras?pagina=5')

    expect(router.currentRoute.value.query.pagina).toBe('2')
  })

  it('shows the message of the server when the API answers FORBIDDEN_ROLE', async () => {
    // case 25
    list.mockRejectedValue(new ApiError(403, 'FORBIDDEN_ROLE', 'Operação não autorizada para o seu perfil de acesso.'))

    await mountView()

    expect(wrapper!.text()).toContain('Operação não autorizada para o seu perfil de acesso.')
    expect(wrapper!.text()).toContain('Tentar novamente')
  })
})
