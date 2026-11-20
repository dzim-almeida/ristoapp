import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { SALES_ROUTE_NAME, SHORTFALLS_HELP, SHORTFALLS_ROUTE_NAME, STOCK_ITEM_ROUTE_NAME } from '../constants'
import { shortfalls, SHORTFALLS_SUMMARY } from '../fixtures'
import { salesService } from '../service'
import ShortfallsView from './ShortfallsView.vue'

let router: Router
let wrapper: VueWrapper | undefined
let queryClient: QueryClient
const stub = { render: () => null }

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

async function mountView(path = '/vendas/divergencias') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/vendas', name: SALES_ROUTE_NAME, component: stub },
      { path: '/vendas/divergencias', name: SHORTFALLS_ROUTE_NAME, component: ShortfallsView },
      { path: '/estoque/insumos/:itemId', name: STOCK_ITEM_ROUTE_NAME, component: stub },
    ],
  })
  await router.push(path)
  queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ShortfallsView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
  return wrapper
}

const page = (rows = shortfalls()) => ({ data: rows, meta: { page: 1, page_size: 20, total_items: rows.length, total_pages: 1 } })

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(salesService, 'listShortfalls').mockResolvedValue(page())
  vi.spyOn(salesService, 'getShortfallsSummary').mockResolvedValue(SHORTFALLS_SUMMARY)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('ShortfallsView', () => {
  it('shows the cards, the filters and the table', async () => {
    // Sales 15 · case 12
    await mountView()

    expect(salesService.listShortfalls).toHaveBeenCalledWith({ search: '', reason: null, page: 1 })
    const cards = wrapper!.get('[data-part="shortfall-cards"]').text()
    expect(cards).toContain('4 insumos')
    expect(cards).toContain('VD-2026-004 e VD-2026-007')
    expect(cards).toContain('03/11/2026')
    expect(cards).toContain('Lançamento VD-2026-004')
    expect(cards).toContain('2 insumos')
    expect(cards).toContain('Com saldo disponível agora')
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 4 de 4 insumos')
    expect(wrapper!.findAll('tbody tr')).toHaveLength(4)
  })

  it('filters by search and reason in the URL, back to page 1', async () => {
    // Sales 15 · case 13
    await mountView('/vendas/divergencias?pagina=2')
    vi.useFakeTimers()
    await wrapper!.get('input[type="search"]').setValue('farinha')
    await vi.advanceTimersByTimeAsync(350)
    vi.useRealTimers()
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ busca: 'farinha' })
    expect(salesService.listShortfalls).toHaveBeenLastCalledWith({ search: 'farinha', reason: null, page: 1 })

    await router.replace({ query: { busca: 'farinha', motivo: 'lote-vencido' } })
    await flushPromises()
    expect(salesService.listShortfalls).toHaveBeenLastCalledWith({ search: 'farinha', reason: 'ONLY_EXPIRED', page: 1 })
  })

  it('resolves the chicken through the dialog and says so', async () => {
    // Sales 15 · case 14
    vi.spyOn(salesService, 'resolveShortfall').mockResolvedValue({
      item_id: shortfalls()[0]!.item_id,
      name: 'Frango (peito)',
      unit: 'kg',
      resolved: '2.300',
      total_value: '71.76',
      still_pending: '0.000',
      postings: [],
    })
    await mountView()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    await wrapper!.findAll('[data-part="resolve"]')[0]!.trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Resolver divergência')
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Resolver divergência')!.click()
    await flushPromises()

    expect(salesService.resolveShortfall).toHaveBeenCalledWith(shortfalls()[0]!.item_id)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
    expect(wrapper!.get('[data-part="notice"]').text()).toBe('Divergência de Frango (peito) resolvida.')
  })

  it('opens the item of the stock from "Ver lote"', async () => {
    // Sales 15 · case 15
    await mountView()
    await wrapper!.get('[data-part="see-lot"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(STOCK_ITEM_ROUTE_NAME)
    expect(router.currentRoute.value.params.itemId).toBe(shortfalls()[3]!.item_id)
  })

  it('offers "Tentar novamente" after a network error', async () => {
    // Sales 15 · case 16
    vi.mocked(salesService.listShortfalls).mockRejectedValue(new ApiError(503, 'SERVICE_UNAVAILABLE', 'Fora do ar'))
    await mountView()
    expect(wrapper!.get('[data-part="list-error"]').text()).toContain('Não foi possível carregar as divergências.')
    vi.mocked(salesService.listShortfalls).mockResolvedValue(page())
    await wrapper!.findAll('button').find((node) => node.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.findAll('tbody tr')).toHaveLength(4)
  })

  it('explains how the resolution works', async () => {
    // Sales 15 · case 17 (the frame draws it on the page, revision 1)
    await mountView()
    expect(wrapper!.get('[data-part="help"]').text()).toContain('Como funciona')
    expect(wrapper!.get('[data-part="help"]').text()).toContain(SHORTFALLS_HELP)
  })
})
