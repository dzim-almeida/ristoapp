import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterLink, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'
import { registerLabelReadingHost } from '@/shared/composables/useLabelReading'

import { CALDO_ITEM, COMPLETED_DETAIL, COMPLETED_FOR_COOK, labelUse, orderDetail, orderItem, PENDING, PRODUCTION_TEST_ROUTES } from '../fixtures'
import { productionService } from '../service'
import OrderDetailView from './OrderDetailView.vue'

let wrapper: VueWrapper | undefined
let router: Router
let host: ReturnType<typeof registerLabelReadingHost> | undefined

async function mountView(role: Role = 'admin', query = '') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      ...PRODUCTION_TEST_ROUTES.map(([path, name]) => ({ path, name, component: { render: () => null } })),
      { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: { render: () => null } },
      { path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } },
    ],
  })
  await router.push(`/producao/${PENDING.id}${query}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(OrderDetailView, { orderId: PENDING.id })) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')
const button = (label: string) => wrapper!.findAll('button').find((node) => node.text() === label)

beforeEach(() => setActivePinia(createPinia()))

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  host?.unregister()
  host = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('OrderDetailView', () => {
  it('opens the completion from ?acao=concluir and takes it off the URL', async () => {
    // Production 06 · case 14
    vi.spyOn(productionService, 'getOrder').mockResolvedValue(orderDetail())
    await mountView('cook', '?acao=concluir')

    expect(dialog()?.textContent).toContain('Concluir produção')
    expect(router.currentRoute.value.query.acao).toBeUndefined()
  })

  it('opens nothing from ?acao=cancelar on a completed order', async () => {
    // Production 06 · case 15
    vi.spyOn(productionService, 'getOrder').mockResolvedValue(COMPLETED_DETAIL)
    await mountView('admin', '?acao=cancelar')

    expect(dialog()).toBeNull()
    expect(router.currentRoute.value.query.acao).toBeUndefined()
  })

  it('closes the dialog and reloads when the order is no longer pending', async () => {
    // Production 06 · case 16
    const get = vi.spyOn(productionService, 'getOrder').mockResolvedValue(orderDetail())
    vi.spyOn(productionService, 'completeOrder').mockRejectedValue(
      new ApiError(409, 'ORDER_NOT_PENDING', 'Esta ordem de produção já foi concluída ou cancelada.'),
    )
    await mountView('admin', '?acao=concluir')
    const input = dialog()!.querySelector<HTMLInputElement>('input[name="actualQuantity"]')!
    input.value = '15'
    input.dispatchEvent(new Event('input'))
    await flushPromises()
    // No portioning comes chosen (F5)
    ;[...dialog()!.querySelectorAll<HTMLButtonElement>('[role="radio"]')].find((node) => node.textContent?.trim() === 'Lote inteiro')!.click()
    await flushPromises()
    const before = get.mock.calls.length

    ;[...dialog()!.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Continuar')!.click()
    await flushPromises()
    ;[...dialog()!.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Conferi, concluir')!.click()
    await flushPromises()

    expect(dialog()).toBeNull()
    expect(wrapper!.text()).toContain('Esta ordem de produção já foi concluída ou cancelada.')
    expect(get.mock.calls.length).toBeGreaterThan(before)
  })

  it('never keeps "Concluir produção" off for stock (Production 21)', async () => {
    // Production 06 · case 17
    vi.spyOn(productionService, 'getOrder').mockResolvedValue(orderDetail())
    await mountView()

    expect(button('Concluir produção')!.attributes()).not.toHaveProperty('disabled')
    expect(wrapper!.find('[data-part="complete-hint"]').exists()).toBe(false)
  })

  it('reads labels in the order through the bridge and reloads it when something changed', async () => {
    // Production 21 · case 11
    host = registerLabelReadingHost()
    const get = vi.spyOn(productionService, 'getOrder').mockResolvedValue(orderDetail())
    await mountView('cook')
    const before = get.mock.calls.length

    await button('Ler etiquetas')!.trigger('click')
    expect(host.pending.value?.request).toEqual({ order: { id: PENDING.id, code: PENDING.code, responsibleName: PENDING.responsible_name } })
    host.settle({ status: 'closed', changed: true })
    await flushPromises()

    expect(get.mock.calls.length).toBeGreaterThan(before)
  })

  it('has no "Ler etiquetas" without a reading host', async () => {
    vi.spyOn(productionService, 'getOrder').mockResolvedValue(orderDetail())
    await mountView()

    expect(button('Ler etiquetas')).toBeUndefined()
  })

  it('gives a reading back from the section of the order', async () => {
    const use = labelUse()
    vi.spyOn(productionService, 'getOrder').mockResolvedValue(orderDetail({ items: [{ ...orderItem('tomate'), item: CALDO_ITEM }], label_uses: [use] }))
    const giveBack = vi.spyOn(productionService, 'returnLabelUse').mockResolvedValue({ ...use, remaining_quantity: '0.000' })
    await mountView('cook')

    // The three dots of the reading (C02), then "Devolver"
    await wrapper!.get('[data-part="order-label-uses"] button[aria-label^="Ações para"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.trim() === 'Devolver')!.click()
    await flushPromises()

    expect(giveBack).toHaveBeenCalledWith(use.id, {})
  })

  it('reloads with the message when the cancellation finds readings', async () => {
    // Production 21 · case 18
    const get = vi.spyOn(productionService, 'getOrder').mockResolvedValue(orderDetail())
    vi.spyOn(productionService, 'cancelOrder').mockRejectedValue(
      new ApiError(409, 'ORDER_HAS_LABEL_USES', 'A ordem tem etiquetas lidas.'),
    )
    await mountView('admin', '?acao=cancelar')
    ;[...dialog()!.querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.includes('Insumos não usados'))!.click()
    await flushPromises()
    const area = dialog()!.querySelector<HTMLTextAreaElement>('textarea[name="justification"]')!
    area.value = 'Ajuste de quantidade no planejamento'
    area.dispatchEvent(new Event('input'))
    await flushPromises()
    const before = get.mock.calls.length

    ;[...dialog()!.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Cancelar produção')!.click()
    await flushPromises()

    expect(document.body.textContent).toContain('Devolva as etiquetas lidas nesta ordem antes de cancelar.')
    expect(get.mock.calls.length).toBeGreaterThan(before)
  })

  it('links the movements of the closing day for the admin, never for the cook', async () => {
    // Production 06 · case 18
    vi.spyOn(productionService, 'getOrder').mockResolvedValue(COMPLETED_DETAIL)
    await mountView('admin')

    const closed = new Date(COMPLETED_DETAIL.closed_at!)
    const day = `${closed.getFullYear()}-${String(closed.getMonth() + 1).padStart(2, '0')}-${String(closed.getDate()).padStart(2, '0')}`
    const link = wrapper!.findAllComponents(RouterLink).find((candidate) => candidate.text() === 'Ver lançamentos')!
    expect(link.props('to')).toEqual({
      name: 'movimentacoes',
      query: { busca: 'OP-2026-084', periodo: 'personalizado', de: day, ate: day },
    })
    expect(wrapper!.find('[data-part="cost-card"]').exists()).toBe(true)
    wrapper!.unmount()

    vi.mocked(productionService.getOrder).mockResolvedValue(COMPLETED_FOR_COOK)
    await mountView('cook')
    expect(wrapper!.find('[data-part="movements-link"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="cost-card"]').exists()).toBe(false)
  })

  it('says when the order does not exist', async () => {
    // Production 06 · case 19
    vi.spyOn(productionService, 'getOrder').mockRejectedValue(new ApiError(404, 'ORDER_NOT_FOUND', 'Ordem de produção não encontrada.'))
    await mountView()

    expect(wrapper!.text()).toContain('Ordem de produção não encontrada.')
  })
})
