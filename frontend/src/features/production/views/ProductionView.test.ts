import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { COMPLETED, LOTS_SUMMARY, order, ORDERS, page, PENDING, PRODUCTION_TEST_ROUTES, SUMMARY } from '../fixtures'
import { productionService } from '../service'
import ProductionView from './ProductionView.vue'

let wrapper: VueWrapper | undefined
const CATEGORY = '6f1c2a3b-4d5e-4f60-8a71-b2c3d4e5f601'

async function mountView(role: Role = 'admin', path = '/producao') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: PRODUCTION_TEST_ROUTES.map(([routePath, name]) => ({ path: routePath, name, component: { render: () => null } })),
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ProductionView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const button = (text: string) => wrapper!.findAll('button').find((candidate) => candidate.text() === text)

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(productionService, 'getSummary').mockResolvedValue(SUMMARY)
  vi.spyOn(productionService, 'listCategoryOptions').mockResolvedValue([{ id: CATEGORY, name: 'Massas' }])
  vi.spyOn(productionService, 'getLotsSummary').mockResolvedValue({
    valid_count: 0,
    expiring_count: 0,
    expired_with_balance_count: 0,
    unlotted_items_count: 0,
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  history.replaceState(null, '')
  vi.restoreAllMocks()
})

describe('ProductionView', () => {
  it('lists every period by default and sends the chosen period and category', async () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date(2026, 9, 30, 15, 0))
    const list = vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    await mountView()
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ categoryId: null, period: null }))
    wrapper!.unmount()

    await mountView('admin', `/producao?periodo=hoje&categoria=${CATEGORY}`)
    vi.useRealTimers()

    expect(list).toHaveBeenLastCalledWith(
      expect.objectContaining({
        categoryId: CATEGORY,
        period: {
          createdFrom: new Date(2026, 9, 30).toISOString(),
          createdTo: new Date(2026, 9, 31).toISOString(),
        },
      }),
    )
  })

  it('gives the cook the same page, with "Nova Produção"', async () => {
    // Production 04 · case 11
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS, 18))
    await mountView('cook')

    expect(wrapper!.get('h1').text()).toBe('Visão Geral de Produção')
    expect(button('Nova Produção')).toBeDefined()
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
    expect(wrapper!.get('[data-part="count"]').text()).toBe('Exibindo 18 ordens')
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 5 de 18 ordens')
    expect(wrapper!.findAll('[data-part="summary"] > li')).toHaveLength(3)
  })

  it('shows the notice brought from the Nova Produção once', async () => {
    // Production 04 · case 12
    history.replaceState({ productionNotice: '2 ordens criadas: OP-2026-085, OP-2026-086' }, '')
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    await mountView()

    expect(wrapper!.text()).toContain('2 ordens criadas: OP-2026-085, OP-2026-086')
    expect(history.state.productionNotice).toBeUndefined()
  })

  it('tells an empty company, an empty filter and a load error apart', async () => {
    // Production 04 · case 13
    const list = vi.spyOn(productionService, 'listOrders').mockResolvedValue(page([]))
    await mountView()
    expect(wrapper!.text()).toContain('Nenhuma ordem de produção ainda.')
    expect(wrapper!.findAll('button').filter((candidate) => candidate.text() === 'Nova Produção')).toHaveLength(2)
    wrapper!.unmount()

    await mountView('admin', '/producao?busca=lasanha')
    expect(wrapper!.text()).toContain('Nenhuma ordem encontrada com esses filtros.')
    expect(button('Limpar filtros')).toBeDefined()
    wrapper!.unmount()

    list.mockRejectedValue(new ApiError(500, 'INTERNAL_ERROR', 'Erro.'))
    await mountView()
    expect(wrapper!.text()).toContain('Não foi possível carregar as ordens de produção.')
    expect(button('Tentar de novo')).toBeDefined()
  })
})

describe('ProductionView with the lots (Production 08)', () => {
  it('hides the alerts of the lots when they are zero, and shows the tabs', async () => {
    // case 17
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    await mountView()

    expect(wrapper!.find('[data-part="alert-expiring"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="alert-expired"]').exists()).toBe(false)
    expect(wrapper!.get('nav[aria-label="Seções de Produções"] [aria-current="page"]').text()).toBe('Visão Geral')
    // Production 11 · cases 1 and 4: the look of the kind selector of the stock, and the module line
    const current = wrapper!.get('nav[aria-label="Seções de Produções"] [aria-current="page"]')
    expect(current.classes()).toEqual(expect.arrayContaining(['border-primary', 'bg-primary-soft', 'text-primary-hover']))
    expect(wrapper!.get('header [data-part="eyebrow"]').text()).toBe('Módulo de produção')
  })

  it('shows the alerts with their links to the lots', async () => {
    // case 17
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    vi.mocked(productionService.getLotsSummary).mockResolvedValue(LOTS_SUMMARY)
    await mountView()

    expect(wrapper!.get('[data-part="alert-expiring"]').text()).toContain('2 lotes')
    await wrapper!.get('[data-part="alert-expired"] button').trigger('click')
    await flushPromises()
    expect(wrapper!.vm.$router.currentRoute.value.fullPath).toBe('/producao/lotes?situacao=vencido')
  })

  it('agrees the verb with a single lot', async () => {
    // Final verification V10: "1 lote sai primeiro", "1 lote bloqueado"
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    vi.mocked(productionService.getLotsSummary).mockResolvedValue({ ...LOTS_SUMMARY, expiring_count: 1, expired_with_balance_count: 1 })
    await mountView()

    expect(wrapper!.get('[data-part="alert-expiring"] p').text()).toBe('1 lote sai primeiro nas próximas saídas')
    expect(wrapper!.get('[data-part="alert-expired"] p').text()).toBe('1 lote bloqueado até o descarte')
  })

  it('shows the separation of a pending order and the lot of a completed one', async () => {
    // case 17
    const lot = { id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e90', code: 'OP-2026-090', item_name: 'Fundo de Legumes', expires_at: '2026-11-08T12:00:00Z' }
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(
      page([
        { ...PENDING, separation_status: 'missing' },
        order({ ...PENDING, id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c10', code: 'OP-2026-091', separation_status: 'separated' }),
        { ...COMPLETED, lot },
      ]),
    )
    await mountView()

    const rows = wrapper!.findAll('tbody tr')
    expect(rows[0]!.get('[data-part="separation"]').text()).toBe('Falta separar')
    // Production 11 · case 2: on the line of the status badge, not under it
    const separation = rows[0]!.get('[data-part="separation"]')
    expect(separation.element.parentElement!.firstElementChild!.textContent).toContain('Pendente')
    expect(rows[1]!.get('[data-part="separation"]').text()).toBe('Separado')
    expect(rows[2]!.get('[data-part="lot"]').text()).toBe('Lote OP-2026-090')
    expect(rows[2]!.get('[data-part="lot"]').attributes('href')).toBe(`/producao/lotes/${lot.id}`)
  })
})

