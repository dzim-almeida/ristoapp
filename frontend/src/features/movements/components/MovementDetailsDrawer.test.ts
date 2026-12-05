import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { PRODUCTION_NOT_REVERSIBLE } from '../constants'
import { OUTGOING, PRODUCTION_OUTPUT, SALE_CONSUMPTION, movement } from '../fixtures'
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

  it('shows "Lançada em" only when the posting is more than a minute away from the fact', async () => {
    // Transactions 21 · case 8
    let panel = await openDrawer(movement({ created_at: '2026-10-20T15:00:00Z', effective_at: '2026-10-13T15:00:00Z' }))
    expect(panel.querySelector('[data-part="posted-at"]')?.textContent).toMatch(/^20\/10\/2026 \d{2}:\d{2}$/)
    expect(panel.textContent).toContain('Lançada em')
    wrapper!.unmount()
    document.body.innerHTML = ''

    panel = await openDrawer(movement({ created_at: '2026-10-13T15:00:50Z', effective_at: '2026-10-13T15:00:00Z' }))
    expect(panel.querySelector('[data-part="posted-at"]')).toBeNull()
    expect(panel.textContent).not.toContain('Lançada em')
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
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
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

  it('shows the production order and why an admin cannot reverse its line', async () => {
    // Transactions 12 · case 05; Transactions 17 · case 13
    useAuthStore().setSession({
      access_token: 't',
      token_type: 'bearer',
      user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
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
        company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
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
})
