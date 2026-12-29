import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { cancelledPurchase, closedPurchase, correctedFlour, placedPurchase, reversedFlour } from '../purchase.fixtures'
import type { SupplierOrder } from '../types'
import SupplierOrderCard from './SupplierOrderCard.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const purchase = placedPurchase()
const [sol, none, horta, alvorada] = purchase.orders as [SupplierOrder, SupplierOrder, SupplierOrder, SupplierOrder]

async function mountCard(order: (typeof purchase.orders)[number], props: Record<string, unknown> = {}, source = purchase) {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })
  await router.push('/')
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(SupplierOrderCard, { purchase: source, order, ...props })) })
  wrapper = mount(Shell, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return wrapper.findComponent(SupplierOrderCard)
}

const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label) as HTMLButtonElement | undefined

describe('SupplierOrderCard (Purchasing 08 §9.4)', () => {
  it('shows the supplier with the main vendor and the formatted phone; without a vendor, only the name', async () => {
    // case 32
    await mountCard(alvorada)
    expect(document.querySelector('h2')!.textContent).toBe('Alvorada')
    expect(document.querySelector('[data-part="vendor"]')!.textContent).toContain('José Santos')
    expect(document.querySelector('[data-part="vendor"]')!.textContent).toContain('(11) 98765-4321')
    wrapper!.unmount()

    await mountCard(horta)
    expect(document.querySelector('h2')!.textContent).toBe('Horta Verde')
    expect(document.querySelector('[data-part="vendor"]')).toBeNull()
  })

  it('draws "Sem fornecedor" with the help text and a secondary button', async () => {
    // case 33
    await mountCard(none)

    expect(document.querySelector('h2')!.textContent).toBe('Sem fornecedor')
    expect(document.querySelector('[data-part="hint"]')!.textContent).toBe('Insumos da compra sem fornecedor definido')
    expect(button('Receber entrega')).toBeTruthy()
  })

  it('shows the delivery strip with title, author, count and total, and "Ver itens" opens the table', async () => {
    // case 34
    await mountCard(alvorada)

    expect(document.querySelector('[data-part="delivery-title"]')!.textContent).toMatch(/^Entrega de \d{2}\/12\/2026 às \d{2}:\d{2}$/)
    expect(document.querySelector('[data-part="delivery-meta"]')!.textContent).toContain('por Marina Lopes')
    expect(document.querySelector('[data-part="delivery-meta"]')!.textContent).toContain('1 insumo')
    expect(document.querySelector('[data-part="delivery-total"]')!.textContent).toContain('302,40')
    expect(document.querySelector('[data-part="delivery-items"]')).toBeNull()

    button('Ver itens')!.click()
    await flushPromises()

    expect(document.querySelector('[data-part="delivery-items"]')!.textContent).toContain('Farinha de trigo')
    expect(document.querySelector('[data-part="delivery-items"]')!.textContent).toContain('8 kg')
    expect(button('Ocultar itens')).toBeTruthy()
  })

  it('shows a missed line as "Pendente" and a line that never came as "Aguardando"', async () => {
    // case 35
    await mountCard(alvorada)
    expect(document.querySelector('[data-part="pending-note"]')!.textContent).toMatch(/^H-012 · não veio na entrega de \d{2}\/12$/)
    expect(document.querySelector('[data-part="pending-badge"]')!.textContent).toBe('Pendente')
    wrapper!.unmount()

    await mountCard(horta)
    expect(document.querySelector('[data-part="pending-badge"]')!.textContent).toBe('Aguardando')
    expect(document.querySelector('[data-part="pending-estimate"]')!.textContent).toContain('35,00')
  })

  it('draws the delivered Pedido as a compact card; two deliveries say "2 entregas · última em"', async () => {
    // case 36
    await mountCard(sol)
    expect(document.querySelector('[data-part="order-compact"]')).toBeTruthy()
    expect(document.querySelector('[data-part="delivered-text"]')!.textContent).toMatch(/^Entregue em \d{2}\/12\/2026 às \d{2}:\d{2} · por Marina Lopes$/)
    expect(document.querySelector('[data-part="order-count"]')!.textContent).toBe('1 insumo')
    expect(button('Receber entrega')).toBeUndefined()
    wrapper!.unmount()

    const twice = { ...sol, deliveries: [...sol.deliveries, { ...sol.deliveries[0]!, id: 'dddddddd-dddd-4ddd-8ddd-ddddddddddd9' }] }
    await mountCard(twice)
    expect(document.querySelector('[data-part="delivered-text"]')!.textContent).toMatch(/^2 entregas · última em /)
  })

  it('names an inactive supplier with a badge', async () => {
    // case 37
    await mountCard({ ...horta, supplier: { ...horta.supplier!, is_active: false } })
    expect(document.body.textContent).toContain('Fornecedor inativo')
  })

  it('names a receipt that came without supplier in "Ver itens"', async () => {
    // case 38
    const flour = purchase.items[0]!
    const source = {
      ...purchase,
      items: purchase.items.map((each) => (each === flour ? { ...each, receipt: { ...each.receipt!, supplier: null } } : each)),
    }
    await mountCard(alvorada, {}, source)

    button('Ver itens')!.click()
    await flushPromises()

    expect(document.querySelector('[data-part="delivery-items"]')!.textContent).toContain('Recebido sem fornecedor')
  })

  it('emits receive and disables the button while another Pedido is being recorded', async () => {
    const card = await mountCard(horta)
    button('Receber entrega')!.click()
    expect(card.emitted('receive')).toHaveLength(1)
    wrapper!.unmount()

    await mountCard(horta, { blocked: true })
    expect(button('Receber entrega')!.disabled).toBe(true)
  })

  describe('after closing and adjusting (Purchasing 09)', () => {
    it('draws a cancelled Pedido compact, with the count and the reasons in "Ver itens"', async () => {
      // case 41
      const cancelled = cancelledPurchase()
      await mountCard(cancelled.orders[2]!, {}, cancelled)

      expect(document.querySelector('[data-part="order-compact"]')).toBeTruthy()
      expect(document.querySelector('[data-part="delivered-text"]')!.textContent).toBe('1 insumo cancelado')
      button('Ver itens')!.click()
      await flushPromises()
      expect(document.querySelector('[data-part="cancelled-lines"]')!.textContent).toContain('Cancelado · Comprada por engano')
    })

    it('shows a corrected line with what it was before', async () => {
      // case 42
      const source = { ...purchase, items: purchase.items.map((each, index) => (index === 0 ? correctedFlour() : each)) }
      await mountCard(alvorada, {}, source)
      button('Ver itens')!.click()
      await flushPromises()

      expect(document.querySelector('[data-part="correction-note"]')!.textContent).toMatch(/^Corrigido em \d{2}\/12 · antes 8 kg por R\$ 302,40$/)
      expect(document.querySelector('[data-part="delivery-items"]')!.textContent).toContain('R$ 280,00')
    })

    it('keeps a reversed receipt in its delivery with "Cancelado" and the reason', async () => {
      // case 43
      const source = { ...purchase, items: purchase.items.map((each, index) => (index === 0 ? reversedFlour() : each)) }
      await mountCard(alvorada, {}, source)
      button('Ver itens')!.click()
      await flushPromises()

      const items = document.querySelector('[data-part="delivery-items"]')!
      expect(items.textContent).toContain('Farinha de trigo')
      expect(items.textContent).toContain('Cancelado')
      expect(items.querySelector('[data-part="cancelled-note"]')!.textContent).toBe('Recebimento cancelado · Entrega recusada na conferência')
    })

    it('says "recebimentos cancelados" on a delivery whose receipts were all reversed', async () => {
      // case 44
      const source = { ...purchase, items: purchase.items.map((each, index) => (index === 0 ? reversedFlour() : each)) }
      const order = { ...alvorada, deliveries: [{ ...alvorada.deliveries[0]!, received_count: 0, received_total: '0.00' }] }
      await mountCard(order, {}, source)

      expect(document.querySelector('[data-part="delivery-meta"]')!.textContent).toContain('recebimentos cancelados')
    })

    it('lists the lines cancelled by the close under a delivered Pedido', async () => {
      const done = closedPurchase()
      await mountCard(done.orders[3]!, {}, done)
      button('Ver itens')!.click()
      await flushPromises()

      expect(document.querySelector('[data-part="cancelled-lines"]')!.textContent).toContain('Milho em lata')
      expect(document.querySelector('[data-part="cancelled-lines"]')!.textContent).toContain('Cancelado · Fornecedor sem estoque')
    })
  })
})
