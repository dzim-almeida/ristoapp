import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { SHORTFALLS_ROUTE_NAME } from '../constants'
import ShortfallsNotice from './ShortfallsNotice.vue'

function router(withShortfalls = true) {
  const stub = { render: () => null }
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: stub },
      ...(withShortfalls ? [{ path: '/vendas/divergencias', name: SHORTFALLS_ROUTE_NAME, component: stub }] : []),
    ],
  })
}

const routerOf = (wrapper: ReturnType<typeof mountNotice>) => wrapper.vm.$router

const mountNotice = (props: { items: number; postings?: number }, withRoute = true) =>
  mount(ShortfallsNotice, { props, global: { plugins: [router(withRoute)] } })

describe('ShortfallsNotice', () => {
  it('says how many items and postings wait, why it matters, and links the shortfalls page', async () => {
    // User review 2026-11-23: the shortfalls action must be visible, not hidden in a card
    const notice = mountNotice({ items: 7, postings: 3 })
    await flushPromises()

    expect(notice.get('[data-part="shortfalls-notice"]').text()).toContain('7 insumos com divergência em 3 lançamentos')
    expect(notice.text()).toContain('Faltou saldo para baixar parte do consumo. Depois de lançar a compra, resolva para completar a baixa e o custo.')
    const action = notice.get('button[data-part="shortfalls-action"]')
    expect(action.text()).toBe('Resolver divergências')
    await action.trigger('click')
    await flushPromises()
    expect(routerOf(notice).currentRoute.value.name).toBe(SHORTFALLS_ROUTE_NAME)
  })

  it('speaks of one item and of the posting itself on its page', () => {
    expect(mountNotice({ items: 1, postings: 1 }).text()).toContain('1 insumo com divergência em 1 lançamento')
    expect(mountNotice({ items: 2 }).text()).toContain('2 insumos com divergência neste lançamento')
  })

  it('shows nothing without open items or without the shortfalls route', () => {
    expect(mountNotice({ items: 0, postings: 0 }).find('[data-part="shortfalls-notice"]').exists()).toBe(false)
    expect(mountNotice({ items: 3, postings: 1 }, false).find('[data-part="shortfalls-notice"]').exists()).toBe(false)
  })
})
