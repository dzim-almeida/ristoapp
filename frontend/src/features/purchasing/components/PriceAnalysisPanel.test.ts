import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { ANALYSIS_PURCHASE_ID, ANALYSIS_TOTALS, ARUGULA, priceAnalysis } from '../purchase.fixtures'
import { purchaseService } from '../service'
import PriceAnalysisPanel from './PriceAnalysisPanel.vue'

let wrapper: VueWrapper | undefined
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.restoreAllMocks()
})

async function mountPanel() {
  wrapper = mount(PriceAnalysisPanel, {
    props: { purchaseId: ANALYSIS_PURCHASE_ID },
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
  return wrapper
}
const part = (name: string) => wrapper!.get(`[data-part="${name}"]`)

describe('PriceAnalysisPanel (Purchasing 19 §9.2)', () => {
  it('shows the three values of the summary with the legends and the red difference', async () => {
    // case 17
    vi.spyOn(purchaseService, 'getPriceAnalysis').mockResolvedValue(priceAnalysis())
    await mountPanel()
    const summary = part('analysis-summary').text()
    expect(summary).toContain('Estimado na compra')
    expect(part('analysis-estimated').text()).toBe('R$ 236,00')
    expect(part('analysis-paid').text()).toBe('R$ 255,70')
    expect(part('analysis-difference').text()).toBe('+R$ 19,70')
    expect(part('analysis-difference').classes()).toContain('text-danger-text')
    expect(summary).toContain('preço de referência no Feito')
    expect(summary).toContain('soma das entregas recebidas')
    expect(summary).toContain('pago − estimado')
  })

  it('shows the legend of the bar and the bar with the share as its label', async () => {
    // case 18
    vi.spyOn(purchaseService, 'getPriceAnalysis').mockResolvedValue(priceAnalysis())
    await mountPanel()
    const legend = part('analysis-legend').text()
    expect(legend).toContain('Estimado R$ 236,00')
    expect(legend).toContain('Pago a mais R$ 19,70')
    expect(legend).toContain('Pago R$ 255,70 · 108,3% do estimado')
    const bar = part('analysis-bar')
    expect(bar.attributes('role')).toBe('img')
    expect(bar.attributes('aria-label')).toBe('Pago R$ 255,70 · 108,3% do estimado')
    expect(bar.find('[data-segment="over"]').exists()).toBe(true)
  })

  it('explains the price effect and the rest of the difference', async () => {
    // case 19
    vi.spyOn(purchaseService, 'getPriceAnalysis').mockResolvedValue(priceAnalysis())
    await mountPanel()
    expect(part('price-effect').text()).toBe('Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados.')
    expect(part('rest').text()).toBe(
      'O resto da diferença (R$ 17,00) não é preço: +R$ 42,00 de Batata asterix, que não tinha preço de referência, e −R$ 25,00 de Rúcula, que não veio.',
    )
    expect(wrapper!.findAll('[data-part="analysis-order"]')).toHaveLength(2)
  })

  it('shows the price drop in green with "Pago a menos" and a bar that is only the paid part', async () => {
    // case 20
    const totals = { ...ANALYSIS_TOTALS, paid_total: '220.00', difference: '-16.00', price_impact: '-16.00', price_impact_percent: '-6.7', without_reference_paid: '0.00', not_received_estimated: '0.00' }
    vi.spyOn(purchaseService, 'getPriceAnalysis').mockResolvedValue(priceAnalysis({ totals }))
    await mountPanel()
    expect(part('price-effect').text()).toBe('Os preços baixaram R$ 16,00 (−6,7%) nos 5 insumos comparados.')
    expect(part('analysis-difference').text()).toBe('−R$ 16,00')
    expect(part('analysis-difference').classes()).toContain('text-success-text')
    expect(part('analysis-legend').text()).toContain('Pago a menos R$ 16,00')
    expect(part('analysis-bar').find('[data-segment="over"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="rest"]').exists()).toBe(false)
  })

  it('shows a purchase where nothing came: paid zero, no red part, and the items that did not come', async () => {
    // case 21
    const totals = {
      ...ANALYSIS_TOTALS,
      paid_total: '0.00',
      difference: '-25.00',
      price_impact: '0.00',
      price_impact_percent: null,
      without_reference_paid: '0.00',
      not_received_estimated: '25.00',
      estimated_total: '25.00',
    }
    vi.spyOn(purchaseService, 'getPriceAnalysis').mockResolvedValue(priceAnalysis({ totals, compared_count: 0, without_reference_count: 0, orders: [], items: [ARUGULA] }))
    await mountPanel()
    expect(part('analysis-paid').text()).toBe('R$ 0,00')
    expect(part('price-effect').text()).toBe('Nenhum insumo tinha preço de referência para comparar.')
    expect(part('rest').text()).toBe('O resto da diferença (−R$ 25,00) não é preço: −R$ 25,00 de Rúcula, que não veio.')
    expect(part('analysis-bar').find('[data-segment="over"]').exists()).toBe(false)
    expect(part('analysis-bar').attributes('aria-label')).toBe('Pago R$ 0,00 · 0,0% do estimado')
  })

  it('shows the message of the server in an info alert when the purchase is not completed, and tells the screen', async () => {
    // case 22
    const message = 'A análise de preços fica disponível quando a compra é concluída.'
    vi.spyOn(purchaseService, 'getPriceAnalysis').mockRejectedValue(new ApiError(409, 'PURCHASE_NOT_COMPLETED', message))
    await mountPanel()
    expect(part('analysis-not-completed').text()).toContain(message)
    expect(wrapper!.emitted('notCompleted')).toHaveLength(1)
    expect(wrapper!.text()).not.toContain('Tentar novamente')
  })

  it('shows the error with "Tentar novamente" that reads again', async () => {
    // case 22
    const spy = vi
      .spyOn(purchaseService, 'getPriceAnalysis')
      .mockRejectedValueOnce(new ApiError(500, 'INTERNAL_ERROR', 'Erro interno. Tente de novo.'))
      .mockResolvedValue(priceAnalysis())
    await mountPanel()
    expect(part('analysis-error').text()).toContain('Erro interno. Tente de novo.')
    await wrapper!.get('[data-part="analysis-error"] button').trigger('click')
    await flushPromises()
    expect(spy).toHaveBeenCalledTimes(2)
    expect(part('analysis-estimated').text()).toBe('R$ 236,00')
  })

  it('shows skeletons while loading', async () => {
    vi.spyOn(purchaseService, 'getPriceAnalysis').mockReturnValue(new Promise(() => {}))
    await mountPanel()
    expect(wrapper!.find('[data-part="analysis-loading"]').exists()).toBe(true)
    expect(wrapper!.attributes('aria-busy')).toBe('true')
  })
})
