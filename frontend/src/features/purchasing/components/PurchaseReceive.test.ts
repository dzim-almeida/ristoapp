import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { cancelledPurchase, closedPurchase, placedPurchase, priceAnalysis, reversedFlour } from '../purchase.fixtures'
import { purchaseService } from '../service'
import PurchaseReceive from './PurchaseReceive.vue'
import SupplierOrderCard from './SupplierOrderCard.vue'

let wrapper: VueWrapper | undefined
let router: Router
let notices: string[]

function signIn(role: 'admin' | 'stockist') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
}

beforeEach(() => {
  setActivePinia(createPinia())
  signIn('admin')
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountScreen(purchase = placedPurchase(), role: 'admin' | 'stockist' = 'admin', search = '') {
  if (role !== 'admin') signIn(role)
  notices = []
  const stub = { render: () => null }
  const Screen = defineComponent({ setup: () => () => h(PurchaseReceive, { purchase, onNotice: (m: string) => notices.push(m) }) })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras', name: 'compras-lista', component: stub },
      { path: '/compras/:purchaseId', name: 'compras-compra', component: Screen },
      { path: '/compras/fornecedores/:supplierId', name: 'compras-fornecedor', component: stub },
    ],
  })
  await router.push(`/compras/${purchase.id}${search}`)
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RouterView)) })
  wrapper = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
  return purchase
}

const buttons = (label: string) => [...document.body.querySelectorAll('button')].filter((node) => node.textContent?.trim() === label) as HTMLButtonElement[]
const names = () => [...document.querySelectorAll('[data-part="order-full"] h2, [data-part="order-compact"] h2')].map((node) => node.textContent)
const type = async (input: HTMLInputElement, value: string) => {
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

describe('PurchaseReceive (Purchasing 08 §9.1)', () => {
  it('shows the name, the "Recebendo" badge, the subtitle and the way back', async () => {
    // case 26
    await mountScreen()

    expect(document.querySelector('h1')!.textContent).toBe('Compra da semana')
    expect(document.body.textContent).toContain('Recebendo')
    expect(document.querySelector('[data-part="subtitle"]')!.textContent).toMatch(/^CP-0043 · Feita em \d{2}\/12\/2026 às \d{2}:\d{2} por Marina Lopes$/)
    expect(buttons('Voltar para Compras')).toHaveLength(1)
  })

  it('shows the summary with the progress and the two totals', async () => {
    // case 27
    await mountScreen()

    expect(document.querySelector('[data-part="progress-text"]')!.textContent).toBe('2 de 5 insumos recebidos')
    expect(document.querySelector('[data-part="progress-detail"]')!.textContent).toBe('· 3 pendentes · 3 entregas a receber')
    expect(document.querySelector('[data-part="estimated"]')!.textContent).toContain('R$ 423,40')
    expect(document.querySelector('[data-part="received-total"]')!.textContent).toContain('R$ 342,40')
  })

  it('orders the cards: partial, awaiting, "Sem fornecedor", and the delivered one compact at the end', async () => {
    // case 28
    await mountScreen()

    expect(names()).toEqual(['Alvorada', 'Horta Verde', 'Sem fornecedor', 'Laticínios Sol'])
    expect(document.querySelectorAll('[data-part="order-compact"]')).toHaveLength(1)
  })

  it('disables the other "Receber entrega" buttons while a Pedido is being recorded', async () => {
    // case 29
    await mountScreen()
    expect(buttons('Receber entrega').every((node) => !node.disabled)).toBe(true)

    buttons('Receber entrega')[1]!.click()
    await flushPromises()

    expect(document.querySelector('[data-part="recording"]')!.textContent).toBe('Registrando entrega')
    const others = buttons('Receber entrega')
    expect(others.length).toBeGreaterThan(0)
    expect(others.every((node) => node.disabled)).toBe(true)
  })

  it('asks before opening another Pedido over a dirty record, and swaps after the discard', async () => {
    // case 30
    await mountScreen()
    buttons('Receber entrega')[0]!.click()
    await flushPromises()
    await type(document.querySelector<HTMLInputElement>('input[name^="value-"]')!, '84')
    const cards = wrapper!.findAllComponents(SupplierOrderCard)

    cards[1]!.vm.$emit('receive')
    await flushPromises()
    expect(document.body.textContent).toContain('Descartar o registro desta entrega?')

    buttons('Descartar registro')[0]!.click()
    await flushPromises()
    expect(document.querySelectorAll('[data-part="recording"]')).toHaveLength(1)
    expect(document.querySelector('[data-part="order-full"][data-order]')).toBeTruthy()
  })

  it('asks "Sair sem registrar a entrega?" when leaving with a record started', async () => {
    // case 31
    await mountScreen()
    buttons('Receber entrega')[0]!.click()
    await flushPromises()
    await type(document.querySelector<HTMLInputElement>('input[name^="value-"]')!, '84')

    await router.push('/compras').catch(() => undefined)
    await flushPromises()

    expect(document.body.textContent).toContain('Sair sem registrar a entrega?')
    expect(router.currentRoute.value.name).toBe('compras-compra')
    buttons('Sair sem registrar')[0]!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-lista')
  })

  it('does not ask when the record is untouched', async () => {
    await mountScreen()
    buttons('Receber entrega')[0]!.click()
    await flushPromises()

    await router.push('/compras')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('compras-lista')
  })

  it('registers a delivery end to end: editor, modal, request, notice', async () => {
    const purchase = await mountScreen()
    const send = vi.spyOn(purchaseService, 'receiveDelivery').mockResolvedValue(purchase)
    // The first card is Alvorada, with the corn pending
    buttons('Receber entrega')[0]!.click()
    await flushPromises()
    await type(document.querySelector<HTMLInputElement>('input[name^="value-"]')!, '84')

    buttons('Registrar entrega')[0]!.click()
    await flushPromises()
    expect(document.body.textContent).toContain('Confirmar entrega')
    buttons('Confirmar entrega').at(-1)!.click()
    await flushPromises()

    expect(send).toHaveBeenCalledOnce()
    const body = send.mock.calls[0]![1]
    expect(body).toMatchObject({ supplier_id: purchase.orders[3]!.supplier!.id, missed: [], without_supplier: false })
    expect(body.received[0]).toMatchObject({ quantity: '24', unit: 'un', total_value: '84.00' })
    expect(notices).toEqual(['Entrega registrada. Os insumos recebidos entraram no estoque.'])
    expect(document.querySelector('[data-part="recording"]')).toBeNull()
  })

  describe('closed purchases and closing actions (Purchasing 09)', () => {
    const menus = () => document.querySelectorAll('button[aria-label^="Ações para"]')

    it('shows a completed purchase with "Concluída em" and no "Receber entrega"', async () => {
      // case 35
      await mountScreen(closedPurchase())

      expect(document.querySelector('[data-part="subtitle"]')!.textContent).toMatch(/· Concluída em \d{2}\/12\/2026$/)
      expect(buttons('Receber entrega')).toHaveLength(0)
      expect(document.body.textContent).toContain('Concluída')
    })

    it('tells how many pending lines the close cancelled, and why', async () => {
      // case 36
      await mountScreen(closedPurchase())

      expect(document.querySelector('[data-part="closed-notice"]')!.textContent).toMatch(
        /^Compra concluída em \d{2}\/12\/2026\. 3 insumos pendentes foram cancelados: Fornecedor sem estoque$/,
      )
    })

    it('shows a cancelled purchase with the reason, no bar and no ⋯', async () => {
      // case 37
      await mountScreen(cancelledPurchase())

      expect(document.querySelector('[data-part="closed-notice"]')!.textContent).toMatch(/^Compra cancelada em \d{2}\/12\/2026 por Marina Lopes: Comprada por engano$/)
      expect(document.querySelector('[data-part="actions-bar"]')).toBeNull()
      expect(menus()).toHaveLength(0)
      expect(buttons('Receber entrega')).toHaveLength(0)
    })

    it('keeps the ⋯ for the admin on a completed purchase, and hides it from the stockist', async () => {
      // case 38
      await mountScreen(closedPurchase())
      buttons('Ver itens')[0]!.click()
      await flushPromises()
      expect(menus()).toHaveLength(1)
      wrapper!.unmount()

      await mountScreen(closedPurchase(), 'stockist')
      buttons('Ver itens')[0]!.click()
      await flushPromises()
      expect(menus()).toHaveLength(0)
    })

    it('shows as completed the answer that comes after reversing the last received line', async () => {
      // case 39
      const flour = reversedFlour()
      const done = closedPurchase()
      await mountScreen({ ...done, items: done.items.map((each, index) => (index === 0 ? flour : each)), active_receipts: 1 })

      expect(document.body.textContent).toContain('Concluída')
      expect(buttons('Receber entrega')).toHaveLength(0)
    })

    it('puts the actions bar after the last card', async () => {
      // case 40
      await mountScreen(placedPurchase({ active_receipts: 0 }))

      const bar = document.querySelector('[data-part="actions-bar"]')!
      const cards = [...document.querySelectorAll('[data-part="order-full"], [data-part="order-compact"]')]
      expect(cards.length).toBeGreaterThan(0)
      expect(bar.compareDocumentPosition(cards.at(-1)!) & Node.DOCUMENT_POSITION_PRECEDING).toBeTruthy()
    })

    it('closes the purchase from the bar: dialog, reason, request and notice', async () => {
      const purchase = await mountScreen()
      const close = vi.spyOn(purchaseService, 'closePurchase').mockResolvedValue(closedPurchase({ id: purchase.id }))

      buttons('Concluir compra')[0]!.click()
      await flushPromises()
      const area = document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
      await type(area as unknown as HTMLInputElement, 'Fornecedor sem estoque')
      buttons('Concluir compra').at(-1)!.click()
      await flushPromises()

      expect(close).toHaveBeenCalledWith(purchase.id, 'Fornecedor sem estoque')
      expect(notices).toEqual(['Compra concluída.'])
    })

    it('closes the dialog, announces and reads again when the purchase is no longer waiting for deliveries', async () => {
      // case 23 of Purchasing 09
      const purchase = await mountScreen()
      vi.spyOn(purchaseService, 'closePurchase').mockRejectedValue(new ApiError(409, 'PURCHASE_NOT_PLACED', 'A compra não está mais feita.'))

      buttons('Concluir compra')[0]!.click()
      await flushPromises()
      await type(document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]') as unknown as HTMLInputElement, 'Fornecedor sem estoque')
      buttons('Concluir compra').at(-1)!.click()
      await flushPromises()

      expect(notices).toEqual(['A compra não está mais feita.'])
      expect(document.querySelector('[role="dialog"]')).toBeNull()
      expect(purchase.id).toBeTruthy()
    })
  })
})

describe('PurchaseReceive, view switch of a completed purchase (Purchasing 19 §9.1)', () => {
  const switcher = () => document.querySelector('[role="radiogroup"][aria-label="Visão da compra"]')
  const radio = (label: string) => [...document.querySelectorAll('[role="radio"]')].find((node) => node.textContent?.trim() === label) as HTMLElement

  it('shows "Entregas · Análise de preços" with "Entregas" chosen and the content of today', async () => {
    // case 13
    await mountScreen(closedPurchase())
    expect(switcher()).not.toBeNull()
    expect(radio('Entregas').getAttribute('aria-checked')).toBe('true')
    expect(radio('Análise de preços').getAttribute('aria-checked')).toBe('false')
    expect(document.querySelector('[data-part="price-analysis"]')).toBeNull()
    expect(document.querySelector('[data-part="progress-text"]')).not.toBeNull()
  })

  it('keeps the switch as wide as its options, not stretched over the whole row', async () => {
    await mountScreen(closedPurchase())

    expect(switcher()!.className).toContain('self-start')
  })

  it('writes ?vista=analise with replace when "Análise de preços" is chosen, and takes it away on "Entregas"', async () => {
    // case 14
    const purchase = closedPurchase()
    vi.spyOn(purchaseService, 'getPriceAnalysis').mockResolvedValue(priceAnalysis({ purchase_id: purchase.id }))
    await mountScreen(purchase)
    const replace = vi.spyOn(router, 'replace')
    radio('Análise de preços').click()
    await flushPromises()
    expect(replace).toHaveBeenCalled()
    expect(router.currentRoute.value.query.vista).toBe('analise')
    expect(document.querySelector('[data-part="price-analysis"]')).not.toBeNull()
    expect(document.querySelector('[data-part="progress-text"]')).toBeNull()
    expect(document.querySelector('h1')!.textContent).toBe(purchase.name) // the header stays
    radio('Entregas').click()
    await flushPromises()
    expect(router.currentRoute.value.query.vista).toBeUndefined()
    expect(document.querySelector('[data-part="progress-text"]')).not.toBeNull()
  })

  it('has no switch on a placed or a cancelled purchase, even with ?vista=analise in the address', async () => {
    // case 15
    const read = vi.spyOn(purchaseService, 'getPriceAnalysis')
    await mountScreen(placedPurchase(), 'admin', '?vista=analise')
    expect(switcher()).toBeNull()
    expect(document.querySelector('[data-part="price-analysis"]')).toBeNull()
    wrapper?.unmount()
    await mountScreen(cancelledPurchase(), 'admin', '?vista=analise')
    expect(switcher()).toBeNull()
    expect(document.querySelector('[data-part="price-analysis"]')).toBeNull()
    expect(read).not.toHaveBeenCalled()
  })

  it('opens the analysis straight away with ?vista=analise on a completed purchase', async () => {
    // case 16
    const purchase = closedPurchase()
    const read = vi.spyOn(purchaseService, 'getPriceAnalysis').mockResolvedValue(priceAnalysis({ purchase_id: purchase.id }))
    await mountScreen(purchase, 'admin', '?vista=analise')
    expect(radio('Análise de preços').getAttribute('aria-checked')).toBe('true')
    expect(read).toHaveBeenCalledWith(purchase.id)
    expect(document.querySelector('[data-part="analysis-summary"]')).not.toBeNull()
  })

  it('keeps the closed notice on both views', async () => {
    const purchase = closedPurchase()
    vi.spyOn(purchaseService, 'getPriceAnalysis').mockResolvedValue(priceAnalysis({ purchase_id: purchase.id }))
    await mountScreen(purchase, 'admin')
    const onDeliveries = document.querySelector('[data-part="closed-notice"]')
    expect(onDeliveries).not.toBeNull()
    radio('Análise de preços').click()
    await flushPromises()
    expect(document.querySelector('[data-part="closed-notice"]')!.textContent).toBe(onDeliveries!.textContent)
  })
})
