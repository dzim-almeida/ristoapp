import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { LOST, LOTS_SUMMARY, LOW_YIELD, PENDING, PRODUCTION_TEST_ROUTES, SUMMARY } from '../fixtures'
import type { LotsSummary, OrderListItem, OrdersSummary } from '../types'
import OrdersSummaryCards from './OrdersSummaryCards.vue'
import OrdersTable from './OrdersTable.vue'

let wrapper: VueWrapper | undefined

/** The admin of the app: the write actions of the menus show (Production 23 §1.5). */
function adminSession() {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Restaurante Bella Massa', role: 'admin', is_owner: false },
  })
}

beforeEach(() => adminSession())

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const NOW = new Date('2026-10-29T18:30:00Z')

async function mountTable(orders: OrderListItem[]) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: PRODUCTION_TEST_ROUTES.map(([path, name]) => ({ path, name, component: { render: () => null } })),
  })
  await router.push('/producao')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(OrdersTable, { orders, now: NOW })) }, {
    attachTo: document.body,
    global: { plugins: [router] },
  })
  return wrapper.findAll('tbody tr')
}

async function menuItems(row: ReturnType<VueWrapper['find']>): Promise<string[]> {
  await row.get('button[aria-label^="Ações para"]').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  return [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim() ?? '')
}

describe('OrdersTable', () => {
  it('names the first column "Código" only', async () => {
    // review of the nomenclature
    await mountTable([PENDING])

    const headers = wrapper!.findAll('thead th').map((cell) => cell.text())
    expect(headers[0]).toBe('Código')
    expect(headers).not.toContain('Código / Data')
  })

  it('shows a pending order with the time it has been open and three actions', async () => {
    // Production 04 · case 07
    const [row] = await mountTable([PENDING])

    expect(row!.text()).toContain('OP-2026-084')
    expect(row!.text()).toContain('Molho de Tomate Rústico')
    expect(row!.text()).toContain('15 L')
    expect(row!.text()).toContain('Pendente')
    expect(row!.get('[data-part="opened-for"]').text()).toBe('aberta há 2 h')
    expect(row!.get('[data-part="actual"]').text()).toBe('—')
    expect(row!.get('[data-part="status-dot"]').classes()).toContain('bg-amber')
    expect(await menuItems(row!)).toEqual(['Ver detalhes', 'Concluir produção', 'Cancelar produção'])
  })

  it('shows a completed order with a low yield', async () => {
    // Production 04 · case 08
    const [row] = await mountTable([LOW_YIELD])

    expect(row!.text()).toContain('Concluída')
    expect(row!.text()).toContain('Rendimento baixo')
    expect(row!.get('[data-part="actual"]').text()).toBe('7 L')
    expect(row!.find('[data-part="opened-for"]').exists()).toBe(false)
  })

  it('mutes a cancelled order with a loss and offers only its details', async () => {
    // Production 04 · case 09
    const [row] = await mountTable([LOST])

    expect(row!.text()).toContain('Cancelada')
    expect(row!.text()).toContain('Com perda')
    expect(row!.classes()).toContain('text-text-muted')
    expect(row!.get('[data-part="status-dot"]').classes()).toContain('bg-text-muted')
    expect(await menuItems(row!)).toEqual(['Ver detalhes'])
  })

  it('links the code to the order', async () => {
    const [row] = await mountTable([PENDING])

    expect(row!.get('a').attributes('href')).toBe(`/producao/${PENDING.id}`)
  })
})

describe('OrdersTable without separation (Production 21)', () => {
  it('has no badge of separation on a pending order', async () => {
    // Production 21 · case 32
    const [row] = await mountTable([PENDING])

    expect(row!.find('[data-part="separation"]').exists()).toBe(false)
    for (const label of ['Separado', 'Falta separar']) expect(row!.text()).not.toContain(label)
  })
})

describe('OrdersSummaryCards', () => {
  it('shows the four cards, the counts of the day and of the lots; "—" in the orders after an error', async () => {
    // Production 04 · case 10; Production 21 · case 5
    const router = createRouter({
      history: createMemoryHistory(),
      routes: PRODUCTION_TEST_ROUTES.map(([path, name]) => ({ path, name, component: { render: () => null } })),
    })
    await router.push('/producao')
    const values = (props: { summary: OrdersSummary | null; lots?: LotsSummary | null; error: boolean }) => {
      wrapper = mount(OrdersSummaryCards, { props: { ...props, loading: false }, global: { plugins: [router] } })
      const texts = wrapper.findAll('[data-part="summary"] > li').map((card) => card.text())
      wrapper.unmount()
      wrapper = undefined
      return texts
    }

    const ok = values({ summary: { pending_count: 4, completed_count: 14, cancelled_count: 2 }, lots: LOTS_SUMMARY, error: false })
    expect(ok).toEqual([
      'Ordens pendentes4',
      'Concluídas hoje14',
      'Vencem em 24 h2',
      'Vencidos com saldo2',
    ])
    const failed = values({ summary: null, error: true })
    expect(failed.slice(0, 2).every((text) => text.includes('—'))).toBe(true)
    // Zero without the summary of the lots
    expect(failed[2]).toContain('Vencem em 24 h0')
  })

  it('links the two cards of expiry to the lots with the filter', async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: PRODUCTION_TEST_ROUTES.map(([path, name]) => ({ path, name, component: { render: () => null } })),
    })
    await router.push('/producao')
    wrapper = mount(OrdersSummaryCards, { props: { summary: SUMMARY, lots: LOTS_SUMMARY, loading: false, error: false }, global: { plugins: [router] } })

    expect(wrapper.get('[data-part="expiring-card"]').attributes('href')).toBe('/producao/lotes?situacao=vence-em-breve')
    expect(wrapper.get('[data-part="expired-card"]').attributes('href')).toBe('/producao/lotes?situacao=vencido')
  })
})
