import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { placedPurchase, purchase, recommendations } from '../purchase.fixtures'
import { purchaseService } from '../service'
import PurchaseView from './PurchaseView.vue'

let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountView(path: string) {
  vi.spyOn(purchaseService, 'getRecommendations').mockResolvedValue(recommendations(0))
  const stub = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras', name: 'compras-lista', component: stub },
      { path: '/compras/nova', name: 'compras-nova', component: PurchaseView },
      { path: '/compras/:purchaseId', name: 'compras-compra', component: PurchaseView, props: true },
    ],
  })
  await router.push(path)
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RouterView)) })
  wrapper = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label)

describe('PurchaseView (Purchasing 06 §9.1)', () => {
  it('mounts the editor of /compras/nova without a GET', async () => {
    // case 50
    const get = vi.spyOn(purchaseService, 'getPurchase')
    await mountView('/compras/nova')

    expect(get).not.toHaveBeenCalled()
    expect(document.querySelector('h1')!.textContent).toBe('Nova compra')
  })

  it('shows the skeleton while loading, then the editor of a draft', async () => {
    // case 51
    let resolve!: (value: ReturnType<typeof purchase>) => void
    vi.spyOn(purchaseService, 'getPurchase').mockReturnValue(new Promise((done) => (resolve = done)))
    await mountView(`/compras/${purchase().id}`)
    expect(document.querySelector('[aria-busy="true"]')).toBeTruthy()

    resolve(purchase())
    await flushPromises()

    expect(document.querySelector('[aria-busy="true"]')).toBeNull()
    expect(document.body.textContent).toContain('CP-0043')
  })

  it('shows "Compra não encontrada" and a way back', async () => {
    // case 52
    vi.spyOn(purchaseService, 'getPurchase').mockRejectedValue(new ApiError(404, 'PURCHASE_NOT_FOUND', 'Compra não encontrada.'))
    await mountView(`/compras/${purchase().id}`)

    expect(document.body.textContent).toContain('Compra não encontrada')
    button('Voltar para Compras')!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-lista')
  })

  it('shows "Tentar novamente" on a network error, which reads again', async () => {
    // case 53
    const get = vi.spyOn(purchaseService, 'getPurchase').mockRejectedValueOnce(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão.'))
    get.mockResolvedValue(purchase())
    await mountView(`/compras/${purchase().id}`)
    expect(document.body.textContent).toContain('Sem conexão.')

    button('Tentar novamente')!.click()
    await flushPromises()

    expect(get).toHaveBeenCalledTimes(2)
    expect(document.body.textContent).toContain('CP-0043')
  })

  it('mounts the receiving screen for a purchase that was already made', async () => {
    // case 50
    vi.spyOn(purchaseService, 'getPurchase').mockResolvedValue(placedPurchase())
    await mountView(`/compras/${purchase().id}`)

    expect(document.body.textContent).not.toContain('Esta compra já foi feita.')
    expect(document.querySelector('h1')!.textContent).toBe('Compra da semana')
    expect(document.querySelector('[data-part="summary"]')).toBeTruthy()
    expect(button('Salvar rascunho')).toBeUndefined()
  })

  it('registers a delivery and shows the new state at once, without a render error (browser check, Purchasing 08)', async () => {
    // regression: the answer arrived while the record still held the old lines and the editor crashed on the new pending ones
    setActivePinia(createPinia())
    // Alvorada with two pending lines (corn and salt): after the delivery of the corn only the salt is pending
    const base = placedPurchase()
    const alvoradaOf = (purchase: ReturnType<typeof placedPurchase>, pending: number, status: 'partial') =>
      purchase.orders.map((order) =>
        order.supplier?.name === 'Alvorada' ? { ...order, status, pending_count: pending, item_ids: [...order.item_ids, base.items[3]!.id] } : order,
      )
    const before = { ...base, orders: alvoradaOf(base, 2, 'partial') }
    const after = placedPurchase({
      received_total: '426.40',
      active_receipts: 3,
      items: base.items.map((each, index) => (index === 1 ? { ...each, status: 'received' as const, missed_delivery: null } : each)),
      orders: alvoradaOf(base, 1, 'partial'),
    })
    vi.spyOn(purchaseService, 'getPurchase').mockResolvedValue(before)
    const send = vi.spyOn(purchaseService, 'receiveDelivery').mockResolvedValue(after)
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    await mountView(`/compras/${before.id}`)
    expect(document.querySelector('[data-part="progress-text"]')!.textContent).toBe('2 de 5 insumos recebidos')

    const full = [...document.querySelectorAll<HTMLElement>('[data-part="order-full"]')].find((node) => node.querySelector('h2')!.textContent === 'Alvorada')!
    ;[...full.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Receber entrega')!.click()
    await flushPromises()
    for (const value of document.querySelectorAll<HTMLInputElement>('input[name^="value-"]')) {
      value.value = '84'
      value.dispatchEvent(new Event('input', { bubbles: true }))
    }
    await flushPromises()
    button('Registrar entrega')!.click()
    await flushPromises()
    ;[...document.querySelectorAll('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Confirmar entrega')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    await flushPromises()

    expect(send).toHaveBeenCalledOnce()
    expect(document.querySelector('[data-part="progress-text"]')!.textContent).toBe('3 de 5 insumos recebidos')
    expect(document.querySelector('[data-part="received-total"]')!.textContent).toContain('426,40')
    expect(warn.mock.calls.filter((call) => String(call[0]).includes('Unhandled error'))).toEqual([])
  })
})
