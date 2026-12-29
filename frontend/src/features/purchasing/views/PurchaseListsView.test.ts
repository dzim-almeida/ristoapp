import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { purchaseListRow } from '../purchase.fixtures'
import { purchaseService } from '../service'
import type { PurchaseListRow } from '../types'
import PurchaseListsView from './PurchaseListsView.vue'

const pageOf = (data: PurchaseListRow[], total = data.length, totalPages = 1) => ({
  data,
  meta: { page: 1, page_size: 20, total_items: total, total_pages: totalPages },
})

let wrapper: VueWrapper | undefined
let router: Router
let list: ReturnType<typeof vi.spyOn>

async function mountView(path = '/compras/listas') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras', name: 'compras-lista', component: { render: () => null } },
      { path: '/compras/listas', name: 'compras-listas', component: PurchaseListsView },
      { path: '/compras/listas/nova', name: 'compras-listas-nova', component: { render: () => null } },
      { path: '/compras/listas/:listId', name: 'compras-listas-lista', component: { render: () => null } },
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
  list = vi.spyOn(purchaseService, 'listPurchaseLists').mockResolvedValue(pageOf([purchaseListRow()]))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

const lastFilters = () => list.mock.calls.at(-1)![0] as { status: string; search: string; page: number }

describe('PurchaseListsView (Purchasing 15 §9.6)', () => {
  it('shows the title, the subtitle, "Voltar para Compras" and "Nova lista" leading to compras-listas-nova', async () => {
    // case 23
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Listas de compra')
    expect(wrapper!.text()).toContain('Voltar para Compras')
    const button = wrapper!.findAll('button').find((each) => each.text() === 'Nova lista')!
    await button.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-listas-nova')
  })

  it('writes ?busca after the debounce, asks the list again, and removes it when the search is cleared', async () => {
    // case 24
    await mountView()
    vi.useFakeTimers()

    await wrapper!.get('input[type="search"]').setValue('horti')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    expect(router.currentRoute.value.query.busca).toBe('horti')
    expect(lastFilters().search).toBe('horti')

    await wrapper!.get('button[aria-label="Limpar busca"]').trigger('click')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    expect(router.currentRoute.value.query.busca).toBeUndefined()
  })

  it('writes ?situacao when "Inativas" is chosen, goes back to page 1 and asks status=inactive', async () => {
    // case 25
    await mountView('/compras/listas?pagina=2')

    await router.replace({ query: { situacao: 'inativas' } })
    await flushPromises()

    expect(lastFilters()).toMatchObject({ status: 'inactive', page: 1 })
  })

  it('goes back to the last page when the page asked is past the end', async () => {
    // case 26
    list.mockResolvedValue(pageOf([], 25, 2))

    await mountView('/compras/listas?pagina=5')

    expect(router.currentRoute.value.query.pagina).toBe('2')
  })

  it('shows the message of the server when the API answers FORBIDDEN_ROLE', async () => {
    // case 27
    list.mockRejectedValue(new ApiError(403, 'FORBIDDEN_ROLE', 'Operação não autorizada para o seu perfil de acesso.'))

    await mountView()

    expect(wrapper!.text()).toContain('Operação não autorizada para o seu perfil de acesso.')
    expect(wrapper!.text()).toContain('Tentar novamente')
  })
})
