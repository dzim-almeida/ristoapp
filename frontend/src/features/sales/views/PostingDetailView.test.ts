import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router, type RouteRecordRaw } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { POSTING_ROUTE_NAME, SALES_ROUTE_NAME } from '../constants'
import { OVERLAP, postingDetail } from '../fixtures'
import { salesService } from '../service'
import { formatDateAt } from '../utils'
import PostingDetailView from './PostingDetailView.vue'

let router: Router
let queryClient: QueryClient
let wrapper: VueWrapper | undefined
const stub = { render: () => null }

async function mountView(query: Record<string, string> = {}) {
  const routes: RouteRecordRaw[] = [
    { path: '/vendas', name: SALES_ROUTE_NAME, component: stub },
    { path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: PostingDetailView },
  ]
  router = createRouter({ history: createMemoryHistory(), routes })
  await router.push({ name: POSTING_ROUTE_NAME, params: { postingId: postingDetail().id }, query })
  queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PostingDetailView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient }]] },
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
const tabs = () => wrapper!.findAll('[role="radio"]')

describe('PostingDetailView', () => {
  it('opens on the sold products and keeps the chosen tab in the URL', async () => {
    // Sales 42 · case 05
    await mountView()
    expect(wrapper!.get('[role="radiogroup"]').attributes('aria-label')).toBe('Conteúdo do lançamento')
    expect(tabs().map((tab) => tab.text())).toEqual(['Produtos vendidos (3)', 'Consumo esperado (7)'])
    expect(wrapper!.get('caption').text()).toBe('Produtos vendidos')

    await tabs()[1]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ aba: 'consumo' })
    expect(wrapper!.get('caption').text()).toBe('Consumo esperado por insumo')

    await tabs()[0]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
    wrapper!.unmount()

    await mountView({ aba: 'consumo' })
    expect(wrapper!.get('caption').text()).toBe('Consumo esperado por insumo')
  })

  it('shows skeletons for the cards and the table while loading', async () => {
    // Sales 42 · case 05
    vi.mocked(salesService.getPosting).mockReturnValue(new Promise(() => {}))
    await mountView()

    const loading = wrapper!.get('[role="status"]')
    expect(loading.findAll('[data-part="loading-card"]')).toHaveLength(4)
    expect(loading.find('[data-part="loading-table"]').exists()).toBe(true)
  })

  it('shows the result of the frame K03: nothing left the stock, expected consumption only', async () => {
    // Sales 21 · case 18
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Lançamento VD-2026-007')
    expect(wrapper!.get('[data-part="status"]').text()).toBe('Confirmado')
    expect(cancelButton().text()).toBe('Cancelar lançamento')
    expect(wrapper!.get('[data-part="no-write-off"]').text()).toBe(
      'Este lançamento não mudou o estoque. O consumo esperado é o que as fichas do dia pedem para esses produtos.',
    )
    expect(wrapper!.get('[data-part="subtitle"]').text()).toBe(
      `Vendas de 03/11 a 09/11/2026 · lançado em ${formatDateAt(postingDetail().confirmed_at)} por Carlos André · curva_abc_de_vendas_09_11_2026.xlsx`,
    )
    const cards = wrapper!.findAllComponents({ name: 'BaseStatCard' }).map((card) => [card.props('label'), card.props('value'), card.props('caption')])
    expect(cards).toEqual([
      ['Faturamento', 'R$ 18.478,00', '92% com ficha ou revenda'],
      ['Consumo esperado', 'R$ 18.432,50', '7 insumos'],
      ['Produtos vendidos', 3, '1 ignorado'],
      ['Período', '7 dias', '03/11 a 09/11/2026'],
    ])
    expect(wrapper!.findAll('thead th').map((header) => header.text())).toEqual([
      'Produto', 'Quantidade', 'Preço médio', 'Faturamento', 'Ligado a',
    ])
    expect(wrapper!.text()).not.toMatch(/divergência|Abaixo do mínimo|Saldo/)
  })

  it('has no notice of a confirmation: the posting page already showed the result', async () => {
    // Sales 38 · case 06
    await mountView()
    expect(wrapper!.find('[data-part="confirmed"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('Lançamento VD-2026-007 confirmado.')
  })

  it('shows a reversal without actions', async () => {
    // Sales 21 · case 18 ("Cancelado")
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
      const field = dialog().querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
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
      const field = dialog().querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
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

  describe('revenue to be confirmed (Sales 32)', () => {
    const open = () => postingDetail({ missing_value_products: 3, value_pending: true })
    const done = () =>
      postingDetail({
        missing_value_products: 3,
        value_confirmed_at: new Date(2026, 11, 30, 9, 12).toISOString(),
        value_confirmed_by_name: 'Rafael Souza',
      })
    const alert = () => wrapper!.find('[data-part="value-pending"]')

    it('confirms from the detail, says so and shows who did it', async () => {
      // Sales 32 · case 10
      vi.mocked(salesService.getPosting).mockResolvedValueOnce(open()).mockResolvedValue(done())
      const confirm = vi.spyOn(salesService, 'confirmValue').mockResolvedValue(done())
      await mountView()
      const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

      expect(alert().text()).toContain('Faturamento a confirmar')
      expect(alert().text()).toContain(
        '3 produtos deste lançamento estão sem valor de venda. O faturamento de R$ 18.478,00 não inclui esses produtos.',
      )
      expect(wrapper!.get('[data-part="result-cards"]').text()).toContain('A confirmar')

      await alert().get('button').trigger('click')
      await flushPromises()

      expect(confirm).toHaveBeenCalledWith(postingDetail().id)
      expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
      expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
      expect(alert().exists()).toBe(false)
      expect(wrapper!.get('[data-part="notice"]').text()).toBe('Faturamento de VD-2026-007 confirmado.')
      // The button used is gone: the title takes the focus
      await new Promise((resolve) => setTimeout(resolve, 120))
      expect(document.activeElement?.id).toBe('posting-title')
      expect(wrapper!.get('[data-part="value-confirmed"]').text()).toBe(
        'Faturamento confirmado por Rafael Souza em 30/12/2026 às 09:12, com 3 produtos sem valor.',
      )
    })

    it.each([
      [new ApiError(409, 'POSTING_ALREADY_REVERSED', 'Already reversed.'), 'O lançamento mudou. Os dados foram atualizados.', 2],
      [new ApiError(404, 'POSTING_NOT_FOUND', 'Not found.'), 'O lançamento mudou. Os dados foram atualizados.', 2],
      [new ApiError(404, 'NOT_FOUND', 'Not found.'), 'Não foi possível confirmar. Tente de novo.', 1],
    ])('explains %s', async (error, message, reads) => {
      // Sales 32 · case 10
      vi.mocked(salesService.getPosting).mockResolvedValue(open())
      vi.spyOn(salesService, 'confirmValue').mockRejectedValue(error)
      await mountView()

      await alert().get('button').trigger('click')
      await flushPromises()

      expect(wrapper!.get('[data-part="notice"]').text()).toBe(message)
      expect(salesService.getPosting).toHaveBeenCalledTimes(reads)
    })

    it('writes one product in the singular and offers no button on a cancelled posting', async () => {
      // Sales 32 · case 10
      vi.mocked(salesService.getPosting).mockResolvedValue(postingDetail({ missing_value_products: 1, value_pending: true }))
      await mountView()
      expect(alert().text()).toContain('1 produto deste lançamento está sem valor de venda.')
      wrapper!.unmount()

      vi.mocked(salesService.getPosting).mockResolvedValue(
        postingDetail({
          missing_value_products: 1,
          value_pending: true,
          status: 'reversed',
          reversal: { reversed_at: '2026-11-16T13:02:00Z', reversed_by_name: 'Marcos Silva', reason: 'Arquivo errado' },
        }),
      )
      await mountView()
      expect(alert().exists()).toBe(false)
    })
  })

  const other = { ...OVERLAP, posting_id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e08', code: 'VD-2026-008', period_start: '2026-11-08', period_end: '2026-11-14' }
  const pending = () => postingDetail({ pending_overlaps: [other], pending_overlaps_total: 1 })

  it('declares a pair from the detail and says so', async () => {
    // Sales 29 · case 13
    vi.mocked(salesService.getPosting).mockResolvedValueOnce(pending()).mockResolvedValue(postingDetail())
    const confirm = vi.spyOn(salesService, 'confirmOverlap').mockResolvedValue(postingDetail())
    await mountView()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    expect(wrapper!.get('[data-part="pending-overlaps"]').text()).toContain('08/11 e 09/11 em comum')
    await wrapper!.get('[data-part="pending-overlaps"] button').trigger('click')
    await flushPromises()

    expect(confirm).toHaveBeenCalledWith(postingDetail().id, [other.posting_id])
    expect(wrapper!.find('[data-part="pending-overlaps"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="notice"]').text()).toBe('Confirmado: VD-2026-007 e VD-2026-008 são vendas diferentes.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })

  it('shows no pending pair on a cancelled posting, and the posting without value', async () => {
    // Sales 29 · case 13 and §8.3
    vi.mocked(salesService.getPosting).mockResolvedValue(
      postingDetail({
        status: 'reversed',
        reversal: { reversed_at: '2026-11-16T13:02:00Z', reversed_by_name: 'Marcos Silva', reason: 'Arquivo errado' },
        pending_overlaps: [other],
        pending_overlaps_total: 1,
      }),
    )
    await mountView()
    expect(wrapper!.find('[data-part="pending-overlaps"]').exists()).toBe(false)
    wrapper!.unmount()

    vi.mocked(salesService.getPosting).mockResolvedValue(
      postingDetail({ coverage: { ...postingDetail().coverage, revenue: { covered: '0.00', total: '0.00', percent: null } } }),
    )
    await mountView()
    expect(wrapper!.get('[data-part="no-value"]').text()).toBe(
      'Este lançamento não tem faturamento. Para incluir, cancele e lance de novo com o valor.',
    )
  })

  it.each([
    ['OVERLAP_INVALID', 'O lançamento mudou. Os dados foram atualizados.', 2],
    ['POSTING_ALREADY_REVERSED', 'O lançamento mudou. Os dados foram atualizados.', 2],
    ['SERVICE_UNAVAILABLE', 'Não foi possível confirmar. Tente de novo.', 1],
  ])('explains %s of a pair', async (code, message, reads) => {
    // Sales 29 · case 14
    vi.mocked(salesService.getPosting).mockResolvedValue(pending())
    vi.spyOn(salesService, 'confirmOverlap').mockRejectedValue(new ApiError(409, code, 'x'))
    await mountView()

    await wrapper!.get('[data-part="pending-overlaps"] button').trigger('click')
    await flushPromises()

    expect(wrapper!.get('[data-part="notice"]').text()).toBe(message)
    expect(salesService.getPosting).toHaveBeenCalledTimes(reads)
  })
})
