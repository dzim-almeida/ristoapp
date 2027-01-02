import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'

import { ORDER_ROUTE_NAME, POSTING_ROUTE_NAME, PURCHASE_ROUTE_NAME } from '../constants'
import { PRODUCTION_OUTPUT, PURCHASE_ENTRY, SALE_CONSUMPTION } from '../fixtures'
import type { MovementOrigin } from '../types'
import MovementReference from './MovementReference.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

function signIn(role: 'admin' | 'stockist') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
}

async function mountReference(origin: MovementOrigin, { withPostingRoute = true, withPurchaseRoute = true } = {}) {
  const stub = { render: () => null }
  const routes: RouteRecordRaw[] = [
    { path: '/', component: stub },
    { path: '/producao/:orderId', name: ORDER_ROUTE_NAME, component: stub },
  ]
  if (withPostingRoute) routes.push({ path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: stub })
  if (withPurchaseRoute) routes.push({ path: '/compras/:purchaseId', name: PURCHASE_ROUTE_NAME, component: stub })
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/')
  const source = origin === 'sales' ? SALE_CONSUMPTION : origin === 'purchasing' ? PURCHASE_ENTRY : PRODUCTION_OUTPUT
  wrapper = mount(MovementReference, {
    props: { reference: source.reference!, origin },
    global: { plugins: [router] },
  })
  await flushPromises()
  return wrapper
}

describe('MovementReference', () => {
  it('links a production line to its order, as before', async () => {
    // Transactions 17 · case 06
    signIn('stockist')
    const view = await mountReference('production')

    const link = view.get('[data-part="order-link"]')
    expect(link.text()).toBe('OP-2026-084')
    expect(link.attributes('href')).toBe(`/producao/${PRODUCTION_OUTPUT.reference!.id}`)
  })

  it('links a sale line to its posting for the admin when the route exists', async () => {
    // Transactions 17 · case 07
    signIn('admin')
    const view = await mountReference('sales')

    const link = view.get('[data-part="posting-link"]')
    expect(link.text()).toBe('VD-2026-001')
    expect(link.attributes('href')).toBe(`/vendas/${SALE_CONSUMPTION.reference!.id}`)
  })

  it('shows the posting code as text when the route is not registered', async () => {
    // Transactions 17 · case 08
    signIn('admin')
    const view = await mountReference('sales', { withPostingRoute: false })

    expect(view.find('[data-part="posting-link"]').exists()).toBe(false)
    expect(view.get('[data-part="posting-code"]').text()).toBe('VD-2026-001')
  })

  it('shows the posting code as text to the stockist', async () => {
    // Transactions 17 · case 09
    signIn('stockist')
    const view = await mountReference('sales')

    expect(view.find('[data-part="posting-link"]').exists()).toBe(false)
    expect(view.get('[data-part="posting-code"]').text()).toBe('VD-2026-001')
  })

  it('links a purchase line to its purchase when the route exists', async () => {
    // Transactions 22 · case 04
    signIn('stockist')
    const view = await mountReference('purchasing')

    const link = view.get('[data-part="purchase-link"]')
    expect(link.text()).toBe('CP-0042')
    expect(link.attributes('href')).toBe(`/compras/${PURCHASE_ENTRY.reference!.id}`)
  })

  it('shows the purchase code as text when the route is not registered', async () => {
    // Transactions 22 · case 05
    signIn('stockist')
    const view = await mountReference('purchasing', { withPurchaseRoute: false })

    expect(view.find('[data-part="purchase-link"]').exists()).toBe(false)
    expect(view.get('[data-part="posting-code"]').text()).toBe('CP-0042')
  })
})
