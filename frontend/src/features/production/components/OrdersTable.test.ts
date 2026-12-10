import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { LOST, LOW_YIELD, PENDING, PRODUCTION_TEST_ROUTES } from '../fixtures'
import type { OrderListItem } from '../types'
import OrdersSummaryCards from './OrdersSummaryCards.vue'
import OrdersTable from './OrdersTable.vue'

let wrapper: VueWrapper | undefined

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

describe('OrdersSummaryCards', () => {
  it('shows the counts, and "—" in the three cards after an error', () => {
    // Production 04 · case 10
    const values = (props: { summary: null | { pending_count: number; completed_count: number; cancelled_count: number }; error: boolean }) => {
      wrapper = mount(OrdersSummaryCards, { props: { ...props, loading: false } })
      const texts = wrapper.findAll('[data-part="summary"] > li').map((card) => card.text())
      wrapper.unmount()
      wrapper = undefined
      return texts
    }

    const ok = values({ summary: { pending_count: 4, completed_count: 14, cancelled_count: 2 }, error: false })
    expect(ok[0]).toContain('Ordens pendentes')
    expect(ok[0]).toContain('4')
    expect(ok[1]).toContain('Concluídas hoje')
    expect(ok[1]).toContain('14')
    expect(ok[2]).toContain('Canceladas hoje')
    expect(ok[2]).toContain('2')
    expect(values({ summary: null, error: true }).every((text) => text.includes('—'))).toBe(true)
  })
})
