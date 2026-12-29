import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router, type RouteRecordRaw } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { POSTING_ROUTE_NAME, SALES_ROUTE_NAME } from '../constants'
import { postingDetail } from '../fixtures'
import { salesService } from '../service'
import PostingDetailView from './PostingDetailView.vue'

let router: Router
let wrapper: VueWrapper | undefined
const stub = { render: () => null }

async function mountView({ state = {} } = {}) {
  const routes: RouteRecordRaw[] = [
    { path: '/vendas', name: SALES_ROUTE_NAME, component: stub },
    { path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: PostingDetailView },
  ]
  router = createRouter({ history: createMemoryHistory(), routes })
  await router.push({ name: POSTING_ROUTE_NAME, params: { postingId: postingDetail().id }, state })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PostingDetailView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(salesService, 'getPosting').mockResolvedValue(postingDetail())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

const cancelButton = () => wrapper!.get('[data-part="cancel"]')

describe('PostingDetailView', () => {
  it('shows the result of the frame K03: nothing left the stock, expected consumption only', async () => {
    // Sales 21 · case 18
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Lançamento VD-2026-007')
    expect(wrapper!.get('[data-part="status"]').text()).toBe('Confirmado')
    expect(cancelButton().text()).toBe('Cancelar lançamento')
    expect(wrapper!.get('[data-part="no-write-off"]').text()).toBe(
      'Este lançamento não baixou nada do estoque. Ele entra na comparação das contagens que cobrem 03/11 a 09/11, como consumo esperado.',
    )
    const cards = wrapper!.findAllComponents({ name: 'BaseStatCard' }).map((card) => [card.props('label'), card.props('value'), card.props('caption')])
    expect(cards).toEqual([
      ['Consumo esperado', 'R$ 18.432,50', '7 insumos'],
      ['Cobertura da receita', '92%', '88% das unidades'],
      ['Período', '7 dias', '03/11 a 09/11/2026'],
      ['Produtos do caixa', 3, '1 ignorado'],
    ])
    expect(wrapper!.findAll('thead th').map((header) => header.text())).toEqual(['Insumo', 'Esperado', 'Valor'])
    expect(wrapper!.text()).not.toMatch(/divergência|Abaixo do mínimo|Saldo/)
  })

  it('says the posting was confirmed when coming from the review, and shows a reversal without actions', async () => {
    // Sales 14 · case 22; Sales 21 · case 18 ("Cancelado")
    await mountView({ state: { confirmed: 'VD-2026-007' } })
    expect(wrapper!.get('[data-part="confirmed"]').text()).toBe('Lançamento VD-2026-007 confirmado.')
    expect(router.options.history.state.confirmed).toBeNull()
    wrapper!.unmount()

    vi.mocked(salesService.getPosting).mockResolvedValue(
      postingDetail({
        status: 'reversed',
        reversal: { reversed_at: new Date(2026, 10, 16, 10, 2).toISOString(), reversed_by_name: 'Marcos Silva', reason: 'Arquivo do dia errado' },
      }),
    )
    await mountView()
    expect(wrapper!.get('[data-part="status"]').text()).toBe('Cancelado')
    expect(wrapper!.get('[data-part="reversed"]').text()).toBe('Cancelado em 16/11/2026 às 10:02 por Marcos Silva. Justificativa: Arquivo do dia errado.')
    expect(wrapper!.find('[data-part="cancel"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="confirmed"]').exists()).toBe(false)
  })

  it('does not repeat the final period of a justification', async () => {
    // Found in the e2e check (V10): "...ponta a ponta.." on the reversal notice
    vi.mocked(salesService.getPosting).mockResolvedValue(
      postingDetail({
        status: 'reversed',
        reversal: { reversed_at: new Date(2026, 10, 16, 10, 2).toISOString(), reversed_by_name: 'Marcos Silva', reason: 'Arquivo do dia errado.' },
      }),
    )
    await mountView()
    expect(wrapper!.get('[data-part="reversed"]').text()).toBe('Cancelado em 16/11/2026 às 10:02 por Marcos Silva. Justificativa: Arquivo do dia errado.')
  })

  it('names the section by a title that exists, also while loading and on an error', async () => {
    // Code review of Sales 14: aria-labelledby pointed to a title not drawn yet
    vi.mocked(salesService.getPosting).mockReturnValue(new Promise(() => {}))
    await mountView()
    const loading = wrapper!.get('section')
    expect(loading.attributes('aria-labelledby')).toBeUndefined()
    expect(loading.attributes('aria-label')).toBe('Lançamento')
    wrapper!.unmount()

    vi.mocked(salesService.getPosting).mockResolvedValue(postingDetail())
    await mountView()
    const loaded = wrapper!.get('section')
    expect(document.getElementById(loaded.attributes('aria-labelledby')!)?.textContent).toBe('Lançamento VD-2026-007')
  })

  it('tells a missing posting apart from a network error', async () => {
    // Sales 14 · case 23
    vi.mocked(salesService.getPosting).mockRejectedValue(new ApiError(404, 'POSTING_NOT_FOUND', 'Lançamento não encontrado.'))
    await mountView()
    expect(wrapper!.get('[data-part="posting-error"]').text()).toContain('Lançamento não encontrado.')
    expect(wrapper!.get('[data-part="posting-error"]').text()).toContain('Voltar para Vendas')
    wrapper!.unmount()

    vi.mocked(salesService.getPosting).mockRejectedValue(new ApiError(503, 'SERVICE_UNAVAILABLE', 'Fora do ar'))
    await mountView()
    expect(wrapper!.get('[data-part="posting-error"]').text()).toContain('Não foi possível carregar o lançamento.')
    vi.mocked(salesService.getPosting).mockResolvedValue(postingDetail())
    await wrapper!.findAll('button').find((node) => node.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.get('h1').text()).toBe('Lançamento VD-2026-007')
  })

  describe('cancellation (Sales 21)', () => {
    const dialog = () => document.querySelector('[role="dialog"]')!
    async function cancelWith(reason = 'Arquivo do caixa de outra semana, enviado por engano') {
      await cancelButton().trigger('click')
      await flushPromises()
      const field = dialog().querySelector<HTMLInputElement>('input[name="reason"]')!
      field.value = reason
      field.dispatchEvent(new Event('input'))
      await flushPromises()
      dialog().querySelector<HTMLButtonElement>('[data-part="confirm-reversal"]')!.click()
      await flushPromises()
    }

    it('cancels the posting, says the stock did not change and shows it cancelled', async () => {
      // Sales 21 · case 18
      const cancelled = postingDetail({
        status: 'reversed',
        reversal: { reversed_at: new Date(2026, 10, 16, 10, 2).toISOString(), reversed_by_name: 'Carla Teste', reason: 'Arquivo do caixa de outra semana' },
      })
      const reverse = vi.spyOn(salesService, 'reversePosting').mockResolvedValue(cancelled)
      await mountView()
      await cancelButton().trigger('click')
      await flushPromises()
      expect(dialog().textContent).toContain('Vendas de 03/11 a 09/11/2026 · 7 insumos')
      vi.mocked(salesService.getPosting).mockResolvedValue(cancelled)
      const field = dialog().querySelector<HTMLInputElement>('input[name="reason"]')!
      field.value = 'Arquivo do caixa de outra semana'
      field.dispatchEvent(new Event('input'))
      await flushPromises()
      dialog().querySelector<HTMLButtonElement>('[data-part="confirm-reversal"]')!.click()
      await flushPromises()

      expect(reverse).toHaveBeenCalledWith(postingDetail().id, { reason: 'Arquivo do caixa de outra semana' })
      expect(wrapper!.get('[data-part="notice"]').text()).toBe('Lançamento VD-2026-007 cancelado. O estoque não mudou.')
      expect(wrapper!.get('[data-part="status"]').text()).toBe('Cancelado')
      expect(wrapper!.find('[data-part="cancel"]').exists()).toBe(false)
      expect(wrapper!.find('[data-part="no-write-off"]').exists()).toBe(false)
    })

    it('keeps the dialog open with its text when the posting was already cancelled, and reloads it', async () => {
      // Sales 21 §7
      vi.spyOn(salesService, 'reversePosting').mockRejectedValue(new ApiError(409, 'POSTING_ALREADY_REVERSED', 'Already reversed.'))
      await mountView()
      expect(salesService.getPosting).toHaveBeenCalledTimes(1)

      await cancelWith()

      expect(dialog().querySelector('[data-part="reverse-error"]')!.textContent).toContain('Este lançamento já foi cancelado.')
      expect(salesService.getPosting).toHaveBeenCalledTimes(2)
    })
  })
})
