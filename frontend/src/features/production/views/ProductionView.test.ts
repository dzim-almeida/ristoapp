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
import { registerLabelReadingHost } from '@/shared/composables/useLabelReading'

import { COMPLETED, expiryAlert, LOTS_SUMMARY, ORDERS, page, PENDING, PRODUCTION_TEST_ROUTES, SUMMARY } from '../fixtures'
import { productionService } from '../service'
import ProductionView from './ProductionView.vue'

let wrapper: VueWrapper | undefined
let host: ReturnType<typeof registerLabelReadingHost> | undefined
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
  })
  vi.spyOn(productionService, 'listExpiryAlerts').mockResolvedValue([])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  host?.unregister()
  host = undefined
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
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 5 de 18 ordens')
    expect(wrapper!.findAll('[data-part="summary"] > li')).toHaveLength(4)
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

describe('ProductionView with the lots (Production 08, Production 21)', () => {
  it('shows the tabs without Separação and zero in the cards of expiry without lots', async () => {
    // case 17; Production 21 · case 5
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    await mountView()

    const tabs = wrapper!.get('nav[aria-label="Seções de Produções"]')
    expect(tabs.get('[aria-current="page"]').text()).toBe('Visão Geral')
    expect(tabs.text()).not.toContain('Separação')
    // Production 11 · cases 1 and 4: the look of the kind selector of the stock, and the module line
    expect(tabs.get('[aria-current="page"]').classes()).toEqual(expect.arrayContaining(['border-primary', 'bg-primary-soft', 'text-primary-hover']))
    expect(wrapper!.get('header [data-part="eyebrow"]').text()).toBe('Módulo de produção')
    expect(wrapper!.get('[data-part="expiring-card"]').text()).toContain('0')
    expect(wrapper!.find('[data-part="alert-expiring"]').exists()).toBe(false)
  })

  it('shows the four cards with the orders of the day and the lots, the two of expiry linked', async () => {
    // Production 21 · case 5
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    vi.mocked(productionService.getLotsSummary).mockResolvedValue(LOTS_SUMMARY)
    await mountView()

    const cards = wrapper!.findAll('[data-part="summary"] > li').map((card) => card.text())
    expect(cards).toEqual([
      'Ordens pendentes4 aguardando conclusão',
      'Concluídas hoje14 desde a meia-noite',
      'Vencem em 24 h2 lotes saem primeiro',
      'Vencidos com saldo2 aguarda descarte',
    ])
    await wrapper!.get('[data-part="expired-card"]').trigger('click')
    await flushPromises()
    expect(wrapper!.vm.$router.currentRoute.value.fullPath).toBe('/producao/lotes?situacao=vencido')
  })

  it('shows the lot of a completed order and no separation', async () => {
    // case 17; Production 21 · case 32
    const lot = { id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e90', code: 'OP-2026-090', item_name: 'Fundo de Legumes', expires_at: '2026-11-08T12:00:00Z' }
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page([PENDING, { ...COMPLETED, lot }]))
    await mountView()

    const rows = wrapper!.findAll('tbody tr')
    expect(rows[0]!.find('[data-part="separation"]').exists()).toBe(false)
    expect(rows[1]!.get('[data-part="lot"]').text()).toBe('Lote OP-2026-090')
    expect(rows[1]!.get('[data-part="lot"]').attributes('href')).toBe(`/producao/lotes/${lot.id}`)
  })

  it('reads a label from the header through the bridge; without a host the button is gone', async () => {
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    await mountView('cook')
    expect(button('Ler etiqueta')).toBeUndefined()
    wrapper!.unmount()

    host = registerLabelReadingHost()
    await mountView('cook')
    await button('Ler etiqueta')!.trigger('click')

    expect(host.pending.value).toEqual({ request: null })
  })
})

describe('ProductionView expiry review (Production 21)', () => {
  const SECOND = expiryAlert({ use_id: '9e8d7c6b-5a4f-4e3d-8c2b-1a0f9e8d7c10', label_lot_code: 'OP-2026-071' })

  async function openDrawer() {
    await button('Ver detalhes')!.trigger('click')
    await flushPromises()
    return () => [...document.querySelectorAll<HTMLElement>('[data-part="expiry-alert"]')]
  }
  const markFirst = async (cards: HTMLElement[]) => {
    ;[...cards[0]!.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Marcar como visto')!.click()
    await flushPromises()
  }

  it('shows the banner to the admin and marks the alerts as seen; the last one closes the drawer', async () => {
    // Production 21 · case 6
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    vi.mocked(productionService.listExpiryAlerts).mockResolvedValue([expiryAlert(), SECOND])
    const seen = vi.spyOn(productionService, 'markExpiryAlertSeen').mockResolvedValue()
    await mountView('admin')

    expect(wrapper!.get('[data-part="expiry-review"]').text()).toContain('2 lotes com validade a revisar')
    expect(wrapper!.get('[data-part="expiry-review"]').text()).toContain('A etiqueta usada na correção da OP vence antes do lote novo.')
    const cards = await openDrawer()
    expect(cards()).toHaveLength(2)
    expect(cards()[0]!.querySelector('[data-part="alert-lot-link"]')!.getAttribute('href')).toBe(`/producao/lotes/${expiryAlert().lot.id}`)

    await markFirst(cards())
    expect(seen).toHaveBeenCalledWith(expiryAlert().use_id)
    expect(cards()).toHaveLength(1)

    await markFirst(cards())
    expect(document.querySelector('[role="dialog"]')).toBeNull()
    expect(wrapper!.find('[data-part="expiry-review"]').exists()).toBe(false)
  })

  it('shows the message and reloads when someone else already marked it', async () => {
    // Production 21 · case 6
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    vi.mocked(productionService.listExpiryAlerts).mockResolvedValue([expiryAlert(), SECOND])
    vi.spyOn(productionService, 'markExpiryAlertSeen').mockRejectedValue(new ApiError(404, 'EXPIRY_ALERT_NOT_FOUND', 'Aviso não encontrado.'))
    await mountView('admin')
    const before = vi.mocked(productionService.listExpiryAlerts).mock.calls.length

    const cards = await openDrawer()
    await markFirst(cards())

    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Este aviso já foi marcado como visto.')
    expect(vi.mocked(productionService.listExpiryAlerts).mock.calls.length).toBeGreaterThan(before)
  })

  it.each(['stockist', 'cook'] as const)('never asks the alerts for the %s', async (role) => {
    // Production 21 · case 7
    vi.spyOn(productionService, 'listOrders').mockResolvedValue(page(ORDERS))
    vi.mocked(productionService.listExpiryAlerts).mockResolvedValue([expiryAlert()])
    await mountView(role)

    expect(productionService.listExpiryAlerts).not.toHaveBeenCalled()
    expect(wrapper!.find('[data-part="expiry-review"]').exists()).toBe(false)
  })
})
