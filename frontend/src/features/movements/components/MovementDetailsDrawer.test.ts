import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { PRODUCTION_NOT_REVERSIBLE, PURCHASE_NOT_REVERSIBLE, PURCHASE_ROUTE_NAME } from '../constants'
import { COMPENSATION, COST_ADJUSTMENT, OUTGOING, PRODUCTION_OUTPUT, PURCHASE_ENTRY, SALE_CONSUMPTION, UNIT_CHANGE, movement } from '../fixtures'
import type { Movement } from '../types'
import MovementDetailsDrawer from './MovementDetailsDrawer.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function openDrawer(value: Movement, extra: Record<string, unknown> = {}) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(MovementDetailsDrawer, { open: true, movement: value, ...extra })) },
    { attachTo: document.body },
  )
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

describe('MovementDetailsDrawer', () => {
  it('shows a reversal with the code, the date and the link to the original', async () => {
    // Transactions 05 · case 13
    const reversal = movement({
      movement_type: 'reversal',
      quantity: '-15.000',
      total_value: '-1500.00',
      balance_after: '45.500',
      reversal_of: { id: '7a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d', code: 'MV-7A1B2C3D' },
      is_reversible: false,
    })

    const panel = await openDrawer(reversal)

    expect(panel.querySelector('h2')?.textContent).toContain('Detalhes do lançamento')
    const description = document.getElementById(panel.getAttribute('aria-describedby')!)!
    expect(description.textContent).toMatch(/^MV-3F2A9C1B · 13\/10\/2026 \d{2}:\d{2}$/)
    expect(panel.textContent).toContain('Estorno de')
    expect(panel.textContent).toContain('MV-7A1B2C3D')
    expect(panel.textContent).toContain('Saldo depois')
    expect(panel.querySelector('[data-part="balance-after"]')?.textContent).toBe('45,5 kg')
    expect(panel.textContent).toContain('Filé mignon · PROD-0012')
  })

  it('shows "—" when there is no balance after', async () => {
    // Transactions 05 · case 13
    const panel = await openDrawer(movement({ balance_after: null }))

    expect(panel.querySelector('[data-part="balance-after"]')?.textContent).toBe('—')
  })

  it('lets an admin reverse from the footer, closing the panel first', async () => {
    // Transactions 07 · case 04
    useAuthStore().setSession({
      access_token: 't',
      token_type: 'bearer',
      user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
    })
    const onReverse = vi.fn()
    const onOpen = vi.fn()
    const panel = await openDrawer(OUTGOING, { onReverse, 'onUpdate:open': onOpen })

    const button = [...panel.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Estornar')!
    button.click()
    await flushPromises()

    expect(onOpen).toHaveBeenCalledWith(false)
    expect(onReverse).toHaveBeenCalledWith(OUTGOING)
  })

  it('shows a cost adjustment with its own labels and without "Estornar"', async () => {
    // Transactions 24 · case 5
    useAuthStore().setSession({
      access_token: 't',
      token_type: 'bearer',
      user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
    })
    const panel = await openDrawer(COST_ADJUSTMENT)

    expect(panel.textContent).toContain('Ajuste de custo')
    expect(panel.querySelector('[data-part="quantity"]')?.textContent).toBe('—')
    expect(panel.textContent).toContain('Custo médio novo')
    expect(panel.textContent).toContain('R$ 40,00 / kg')
    expect(panel.textContent).toContain('Diferença no estoque')
    expect(panel.querySelector('[data-part="total-value"]')?.textContent).toBe('-R$ 100,00')
    expect(panel.textContent).not.toContain('Custo unitário')
    expect([...panel.querySelectorAll('button')].some((node) => node.textContent?.trim() === 'Estornar')).toBe(false)
  })

  it('shows a change of unit with its signs and without "Estornar"', async () => {
    // Inventory 64 · case 18
    useAuthStore().setSession({
      access_token: 't',
      token_type: 'bearer',
      user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
    })
    const panel = await openDrawer(UNIT_CHANGE)

    expect(panel.textContent).toContain('Troca de unidade')
    expect(panel.querySelector('[data-part="quantity"]')?.textContent).toBe('-10 kg')
    expect(panel.querySelector('[data-part="total-value"]')?.textContent).toBe('-R$ 500,00')
    expect([...panel.querySelectorAll('button')].some((node) => node.textContent?.trim() === 'Estornar')).toBe(false)
  })

  it('says which reversal a compensation closes', async () => {
    // Transactions 26 · case 7
    const panel = await openDrawer(COMPENSATION)

    expect(panel.textContent).toContain('Compensa o estorno')
    expect(panel.querySelector('[data-part="link"]')?.textContent).toBe('MV-2A3B4C5D')
    expect(panel.querySelector('[data-part="total-value"]')?.textContent).toBe('+R$ 250,00')
  })

  it('shows the production order and why an admin cannot reverse its line', async () => {
    // Transactions 12 · case 05; Transactions 17 · case 13
    useAuthStore().setSession({
      access_token: 't',
      token_type: 'bearer',
      user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
    })
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { render: () => null } },
        { path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } },
      ],
    })
    await router.push('/')
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(MovementDetailsDrawer, { open: true, movement: PRODUCTION_OUTPUT })) },
      { attachTo: document.body, global: { plugins: [router] } },
    )
    await flushPromises()
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!

    expect(dialog.textContent).toContain('Ordem de produção')
    expect(dialog.querySelector('[data-part="order-link"]')!.getAttribute('href')).toBe(`/producao/${PRODUCTION_OUTPUT.reference!.id}`)
    expect(dialog.querySelector('[data-part="not-reversible"]')!.textContent?.trim()).toBe(
      PRODUCTION_NOT_REVERSIBLE,
    )
    expect([...dialog.querySelectorAll('button')].some((node) => node.textContent?.trim() === 'Estornar')).toBe(false)
  })

  describe('a sale line (Transactions 17)', () => {
    function signIn(role: 'admin' | 'stockist') {
      useAuthStore().setSession({
        access_token: 't',
        token_type: 'bearer',
        user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
        company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
      })
    }

    async function openSale() {
      const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })
      await router.push('/')
      wrapper = mount(
        { render: () => h(BaseTooltipProvider, () => h(MovementDetailsDrawer, { open: true, movement: SALE_CONSUMPTION })) },
        { attachTo: document.body, global: { plugins: [router] } },
      )
      await flushPromises()
      return document.querySelector<HTMLElement>('[role="dialog"]')!
    }

    it('names the posting and tells the admin it is reversed only as a whole', async () => {
      // Transactions 17 · case 11
      signIn('admin')
      const dialog = await openSale()

      expect(dialog.querySelector('[data-part="reference-label"]')!.textContent?.trim()).toBe('Lançamento de vendas')
      expect(dialog.querySelector('[data-part="posting-code"]')!.textContent).toBe('VD-2026-001')
      expect(dialog.querySelector('[data-type="sale_consumption"]')!.textContent).toBe('Consumo de vendas')
      expect(dialog.querySelector('[data-part="not-reversible"]')!.textContent?.trim()).toBe(
        'Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas.',
      )
      expect([...dialog.querySelectorAll('button')].some((node) => node.textContent?.trim() === 'Estornar')).toBe(false)
    })

    it('shows no note to the stockist', async () => {
      // Transactions 17 · case 12
      signIn('stockist')
      const dialog = await openSale()

      expect(dialog.querySelector('[data-part="posting-code"]')!.textContent).toBe('VD-2026-001')
      expect(dialog.querySelector('[data-part="not-reversible"]')).toBeNull()
    })
  })

  describe('an Entrada of a purchase (Transactions 22)', () => {
    it('names the purchase, links it and says it is reversed only through the purchase', async () => {
      // Transactions 22 · case 06
      useAuthStore().setSession({
        access_token: 't',
        token_type: 'bearer',
        user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
        company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
      })
      const stub = { render: () => null }
      const router = createRouter({
        history: createMemoryHistory(),
        routes: [
          { path: '/', component: stub },
          { path: '/compras/:purchaseId', name: PURCHASE_ROUTE_NAME, component: stub },
        ],
      })
      await router.push('/')
      wrapper = mount(
        { render: () => h(BaseTooltipProvider, () => h(MovementDetailsDrawer, { open: true, movement: PURCHASE_ENTRY })) },
        { attachTo: document.body, global: { plugins: [router] } },
      )
      await flushPromises()
      const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!

      expect(dialog.querySelector('[data-part="reference-label"]')!.textContent?.trim()).toBe('Compra')
      expect(dialog.querySelector('[data-part="purchase-link"]')!.textContent?.trim()).toBe('CP-0042')
      expect(dialog.querySelector('[data-part="not-reversible"]')!.textContent?.trim()).toBe(PURCHASE_NOT_REVERSIBLE)
      expect([...dialog.querySelectorAll('button')].some((node) => node.textContent?.trim() === 'Estornar')).toBe(false)
    })
  })
})
