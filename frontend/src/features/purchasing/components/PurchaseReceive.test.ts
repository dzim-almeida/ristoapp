import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { placedPurchase } from '../purchase.fixtures'
import { purchaseService } from '../service'
import PurchaseReceive from './PurchaseReceive.vue'
import SupplierOrderCard from './SupplierOrderCard.vue'

let wrapper: VueWrapper | undefined
let router: Router
let notices: string[]

beforeEach(() => {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountScreen(purchase = placedPurchase()) {
  notices = []
  const stub = { render: () => null }
  const Screen = defineComponent({ setup: () => () => h(PurchaseReceive, { purchase, onNotice: (m: string) => notices.push(m) }) })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras', name: 'compras-lista', component: stub },
      { path: '/compras/:purchaseId', name: 'compras-compra', component: Screen },
      { path: '/estoque/fornecedores/:supplierId', name: 'estoque-fornecedor', component: stub },
    ],
  })
  await router.push(`/compras/${purchase.id}`)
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
})
