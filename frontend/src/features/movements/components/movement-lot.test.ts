import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { MANUAL_MOVEMENT_GONE } from '../constants'
import { movement, movementItem } from '../fixtures'
import { movementsService } from '../service'
import MovementsView from '../views/MovementsView.vue'
import MovementDetailsDrawer from './MovementDetailsDrawer.vue'
import MovementDrawer from './MovementDrawer.vue'
import MovementTypeBadge from './MovementTypeBadge.vue'

// Transactions 14 wrote the Saída with lot; Transactions 20 took it out (Inventory 29): the lots
// stay in the history only, and the shortcut of the lot page opens nothing

const SEMI_ID = '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d'
const CHOSEN_ID = '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e84'
const EXPIRES_AT = '2026-11-06T17:32:00Z'

let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'stockist', is_owner: false },
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('the Entrada without lot (Transactions 20 · case 01)', () => {
  it('has no lot field nor QR reader', async () => {
    vi.spyOn(movementsService, 'getItem').mockResolvedValue(movementItem())
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(MovementDrawer, { open: true })) },
      { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()
    const panel = document.querySelector<HTMLElement>('[role="dialog"]')!
    expect(panel.querySelector('[data-part="lot-field"]')).toBeNull()
    expect(panel.textContent).not.toContain('Ler QR')
  })
})

describe('the history with lots', () => {
  it('labels the Saída of an order "Consumo em produção" and the old manual one "Saída"', () => {
    // Transactions 20 §6.2
    expect(mount(MovementTypeBadge, { props: { type: 'production_use', origin: 'production' } }).text()).toBe('Consumo em produção')
    expect(mount(MovementTypeBadge, { props: { type: 'production_use', origin: null } }).text()).toBe('Saída')
  })

  it('lists the lots of the line in the details, "Sem lote" first', async () => {
    // case 12
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { render: () => null } },
        { path: '/producao/lotes/:lotId', name: 'producao-lote', component: { render: () => null } },
        { path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } },
      ],
    })
    wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(MovementDetailsDrawer, {
              open: true,
              movement: movement({
                movement_type: 'production_use',
                quantity: '-3.000',
                lots: [
                  { lot: null, quantity: '-1.000' },
                  { lot: { id: CHOSEN_ID, code: 'OP-2026-084', expires_at: EXPIRES_AT }, quantity: '-2.000' },
                ],
              }),
            }),
          ),
      },
      { attachTo: document.body, global: { plugins: [router] } },
    )
    await flushPromises()
    const lots = document.querySelector('[data-part="lots"]')!
    expect(lots.textContent).toContain('Sem lote')
    expect(lots.querySelector('a')!.getAttribute('href')).toBe(`/producao/lotes/${CHOSEN_ID}`)
  })
})

describe('MovementsView from the lot page', () => {
  it('opens nothing on ?novo=saida, says why and cleans the URL', async () => {
    // Transactions 20 · case 04
    vi.spyOn(movementsService, 'listMovements').mockResolvedValue({ data: [], meta: { page: 1, page_size: 20, total_items: 0, total_pages: 0 } })
    vi.spyOn(movementsService, 'getSummary').mockResolvedValue({ purchases_value: '0.00', production_use_value: '0.00', waste_value: '0.00', reversals_count: 0 })
    vi.spyOn(movementsService, 'listCategoryOptions').mockResolvedValue([])
    const router: Router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } },
        { path: '/movimentacoes/importar', name: 'movimentacoes-importar', component: { render: () => null } },
        { path: '/producao/lotes/:lotId', name: 'producao-lote', component: { render: () => null } },
        { path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } },
      ],
    })
    await router.push(`/movimentacoes?novo=saida&insumo=${SEMI_ID}&lote=${CHOSEN_ID}`)
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(MovementsView)) },
      { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()

    expect(document.querySelector('[role="dialog"]')).toBeNull()
    expect(document.body.textContent).toContain(MANUAL_MOVEMENT_GONE)
    expect(router.currentRoute.value.query).toEqual({})
  })
})
