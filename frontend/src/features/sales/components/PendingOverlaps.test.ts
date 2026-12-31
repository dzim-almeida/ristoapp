import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { POSTING_ROUTE_NAME } from '../constants'
import { OVERLAP, postingDetail } from '../fixtures'
import PendingOverlaps from './PendingOverlaps.vue'

const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: { render: () => null } }],
})

const overlap = (n: number, start = '2026-11-08', end = '2026-11-14') => ({
  ...OVERLAP, posting_id: `1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e${String(n).padStart(2, '0')}`, code: `VD-2026-0${String(n).padStart(2, '0')}`,
  period_start: start, period_end: end,
})

const mountWith = (overrides: Parameters<typeof postingDetail>[0]) =>
  mount(PendingOverlaps, { props: { posting: postingDetail(overrides) }, global: { plugins: [router] } })

describe('PendingOverlaps', () => {
  it('lists each posting with the days in common and declares the chosen one', async () => {
    // Sales 29 · case 12
    const wrapper = mountWith({ pending_overlaps: [overlap(8), overlap(9, '2026-11-09', '2026-11-09')], pending_overlaps_total: 2 })

    expect(wrapper.text()).toContain('Período repetido com outro lançamento')
    expect(wrapper.get('[data-part="pending-overlaps"]').attributes('role')).toBe('status')
    expect(wrapper.text()).toContain(
      'O CMV % e o consumo esperado das contagens desses dias não aparecem até você resolver. Se for a mesma venda, cancele um dos lançamentos.',
    )
    const rows = wrapper.findAll('li')
    expect(rows[0]!.text()).toContain('VD-2026-008 (08/11 a 14/11/2026): 08/11 e 09/11 em comum')
    expect(rows[1]!.text()).toContain('VD-2026-009 (09/11 a 09/11/2026): 09/11 em comum')
    expect(rows[0]!.get('a').text()).toBe('VD-2026-008')
    expect(wrapper.text()).not.toContain('e mais')

    await rows[1]!.get('button').trigger('click')
    expect(wrapper.emitted('confirm')).toEqual([[overlap(9, '2026-11-09', '2026-11-09')]])
  })

  it('says how many are left beyond the ten listed', () => {
    const wrapper = mountWith({ pending_overlaps: Array.from({ length: 10 }, (_, n) => overlap(n + 10)), pending_overlaps_total: 12 })

    expect(wrapper.text()).toContain('e mais 2 lançamentos. Eles aparecem aqui depois destes.')
  })

  it('shows nothing without a pending pair', () => {
    expect(mountWith({}).find('[data-part="pending-overlaps"]').exists()).toBe(false)
  })
})
