import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { POSTING_ROUTE_NAME } from '../constants'
import { posting, POSTINGS } from '../fixtures'
import type { PostingListEntry } from '../types'
import PostingRevenue from './PostingRevenue.vue'
import PostingsTable from './PostingsTable.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
})

/** A phone: the list turns into cards (decision 256). jsdom has no matchMedia of its own. */
function onPhone(): void {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: query === '(max-width: 639px)',
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
}

async function mountTable(props: { postings: PostingListEntry[] } & Record<string, unknown>, { withPostingRoute = false } = {}) {
  const stub = { render: () => null }
  const routes: RouteRecordRaw[] = [{ path: '/', component: stub }]
  if (withPostingRoute) routes.push({ path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: stub })
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(PostingsTable, props)) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return wrapper
}

describe('PostingsTable', () => {
  it('shows each posting as the frame', async () => {
    // Sales 10 · case 06
    const view = await mountTable({ postings: POSTINGS })
    const rows = view.findAll('tbody tr')

    expect(rows).toHaveLength(5)
    const first = rows[0]!
    expect(first.get('[data-part="code"]').text()).toBe('VD-2026-007')
    expect(first.get('[data-part="code"]').classes()).toEqual(expect.arrayContaining(['font-mono', 'text-primary']))
    expect(first.get('[data-part="confirmed-at"]').text()).toMatch(/^10\/11\/2026 · \d{2}:12$/)
    expect(first.get('[data-part="period"]').text()).toBe('03/11 a 09/11/2026')
    expect(first.get('[data-part="origin"]').text()).toBe('Excel · 169 produtos')
    expect(first.get('[data-part="revenue"]').text()).toBe('R$ 18.478,00')
    expect(first.get('[data-part="coverage"]').text()).toBe('92% com ficha ou revenda')
    expect(view.findAll('thead th').map((header) => header.text())).toEqual([
      'Lançamento', 'Vendas de', 'Faturamento', 'Situação', 'Responsável', 'Ações',
    ])
    expect(first.find('[data-part="shortfall"]').exists()).toBe(false)
    expect(first.get('[data-part="status"]').text()).toBe('Confirmado')
    expect(first.text()).toContain('Carlos André')
    const reversed = rows[2]!.getComponent({ name: 'PostingStatusBadge' }).getComponent({ name: 'BaseBadge' })
    expect(reversed.text()).toBe('Cancelado')
    expect(reversed.props('tone')).toBe('neutral')
    expect(view.text()).not.toContain('divergência')
  })

  it('tells the revenue to be confirmed, a posting without value and an API that sends neither', async () => {
    // Sales 32 · case 11
    const { total_revenue: _total, value_pending: _pending, ...old } = posting()
    const view = await mountTable({
      postings: [
        posting({ value_pending: true, total_revenue: '6265.09' }),
        posting({ id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e11', total_revenue: null, revenue_percent: null }),
        { ...old, id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e12' } as PostingListEntry,
      ],
    })
    const [pending, without, older] = view.findAll('tbody tr')

    expect(view.findAll('thead th').map((header) => header.text())).toContain('Faturamento')
    expect(pending!.get('[data-part="revenue"]').text()).toBe('R$ 6.265,09')
    const badge = pending!.getComponent('[data-part="value-pending"]')
    expect(badge.text()).toBe('A confirmar')
    expect((badge as unknown as { props: (name: string) => string }).props('tone')).toBe('amber')
    expect(without!.get('[data-part="revenue"]').text()).toBe('—')
    expect(without!.get('[data-part="coverage"]').text()).toBe('sem valor')
    expect(older!.get('[data-part="revenue"]').text()).toBe('92%')
    expect(older!.find('[data-part="coverage"]').exists()).toBe(false)
  })

  it('offers "Cancelar lançamento" in the menu only on a confirmed posting', async () => {
    // Sales 21 · case 6
    const view = await mountTable({ postings: POSTINGS }, { withPostingRoute: true })
    const menuOf = async (index: number) => {
      await view.findAll('tbody tr')[index]!.get('button[aria-label^="Ações para"]').trigger('keydown', { key: 'Enter' })
      await flushPromises()
      return [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())
    }

    expect(await menuOf(0)).toEqual(['Ver lançamento', 'Cancelar lançamento'])
    const cancel = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Cancelar'))!
    cancel.click()
    await flushPromises()
    expect(view.findComponent(PostingsTable).emitted('cancel')).toEqual([[POSTINGS[0]]])

    expect(await menuOf(2)).toEqual(['Ver lançamento'])
  })

  it('links the code to the posting only when its route exists', async () => {
    // Sales 10 · D4
    const without = await mountTable({ postings: POSTINGS })
    expect(without.find('[data-part="posting-link"]').exists()).toBe(false)
    without.unmount()

    const linked = await mountTable({ postings: POSTINGS }, { withPostingRoute: true })
    expect(linked.get('[data-part="posting-link"]').attributes('href')).toBe(`/vendas/${POSTINGS[0]!.id}`)
  })

  it('tells an empty history, empty filters and a failed load apart', async () => {
    // Sales 10 · case 07
    const empty = await mountTable({ postings: [], canPost: true })
    expect(empty.text()).toContain('Nenhum lançamento ainda.')
    expect(empty.findAll('button').some((button) => button.text() === 'Lançar vendas')).toBe(true)
    // Sales 21 · case 6
    expect(empty.text()).toContain('Lance as vendas do caixa para começar.')
    empty.unmount()

    const filtered = await mountTable({ postings: [], hasFilters: true })
    expect(filtered.text()).toContain('Nenhum lançamento com esses filtros.')
    await filtered.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    expect(filtered.findComponent(PostingsTable).emitted('clearFilters')).toHaveLength(1)
    filtered.unmount()

    const failed = await mountTable({ postings: [], error: 'Não foi possível carregar os lançamentos.' })
    expect(failed.text()).toContain('Não foi possível carregar os lançamentos.')
    await failed.findAll('button').find((button) => button.text() === 'Tentar de novo')!.trigger('click')
    expect(failed.findComponent(PostingsTable).emitted('retry')).toHaveLength(1)
  })

  it('turns each posting into a card on a phone, with the actions in sight', async () => {
    // Sales 41 · case 08
    onPhone()
    const view = await mountTable({ postings: POSTINGS }, { withPostingRoute: true })
    const cards = view.findAll('[data-part="card"]')

    expect(view.find('table').exists()).toBe(false)
    expect(cards).toHaveLength(5)
    const first = cards[0]!
    expect(first.get('[data-part="period"]').text()).toBe('03/11 a 09/11/2026')
    expect(first.get('[data-part="code"]').text()).toBe('VD-2026-007')
    expect(first.get('[data-part="status"]').text()).toBe('Confirmado')
    expect(first.get('[data-part="revenue"]').text()).toBe('R$ 18.478,00')
    expect(first.text()).toContain('Excel · 169 produtos')
    expect(first.text()).toContain('Carlos André')
    const actions = (index: number) => cards[index]!.findAll('button').map((button) => button.text())
    expect(actions(0)).toEqual(['Ver lançamento', 'Cancelar lançamento'])
    expect(actions(2)).toEqual(['Ver lançamento'])

    await first.findAll('button')[0]!.trigger('click')
    await first.findAll('button')[1]!.trigger('click')
    const table = view.findComponent(PostingsTable)
    expect(table.emitted('open')).toEqual([[POSTINGS[0]]])
    expect(table.emitted('cancel')).toEqual([[POSTINGS[0]]])
  })

  it('never shows the share with a recipe on a manual entry: it is always whole', () => {
    // Sales 42 §7.1
    const manual = { ...POSTINGS[0]!, source: 'manual' as const, total_revenue: '987.00', revenue_percent: '100.0' }
    const wrapper = mount(PostingRevenue, { props: { posting: manual } })

    expect(wrapper.text()).toBe('R$ 987,00')
  })
})
