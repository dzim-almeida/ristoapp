import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import { ANALYSIS_ORDER_1, ARUGULA, analysisLine, CARROT, POTATO, TOMATO } from '../purchase.fixtures'
import { analysisOrderLines } from '../utils'
import { priceAnalysis } from '../purchase.fixtures'
import PriceAnalysisOrderCard from './PriceAnalysisOrderCard.vue'

let wrapper: VueWrapper | undefined
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

function mountCard(props: Partial<{ order: typeof ANALYSIS_ORDER_1; lines: ReturnType<typeof analysisLine>[] }> = {}) {
  const lines = props.lines ?? analysisOrderLines(priceAnalysis(), ANALYSIS_ORDER_1)
  wrapper = mount(PriceAnalysisOrderCard, { props: { order: props.order ?? ANALYSIS_ORDER_1, lines } })
  return wrapper
}
const row = (name: string) => [...wrapper!.element.querySelectorAll('tbody tr')].find((tr) => tr.textContent?.includes(name))!

describe('PriceAnalysisOrderCard (Purchasing 19 §9.4)', () => {
  it('shows the supplier, the count and the three totals', () => {
    // case 23
    mountCard()
    const text = wrapper!.text()
    expect(wrapper!.get('[data-part="order-name"]').text()).toBe('Hortifrúti Boa Safra')
    expect(wrapper!.get('[data-part="order-count"]').text()).toBe('4 insumos')
    expect(wrapper!.get('[data-part="order-totals"]').text()).toContain('Estimado')
    expect(text).toContain('R$ 95,80')
    expect(text).toContain('R$ 114,90')
    expect(wrapper!.get('[data-part="order-difference"]').text()).toBe('+R$ 19,10')
    expect(wrapper!.get('[data-part="order-difference"]').classes()).toContain('text-danger-text')
    expect(wrapper!.get('table caption').text()).toBe('Análise de preços de Hortifrúti Boa Safra')
  })

  it('shows a compared line with the reference, the paid price, the unit difference and the impact', () => {
    // case 24
    mountCard()
    const cells = [...row('Tomate italiano').querySelectorAll('td')].map((td) => td.textContent?.replace(/\s+/g, ' ').trim())
    expect(cells[0]).toContain('SKU H-008')
    expect(cells[1]).toBe('9 kg')
    expect(cells[2]).toBe('R$ 5,20/kg')
    expect(cells[3]).toBe('R$ 5,60/kgR$ 50,40')
    expect(cells[4]).toBe('+R$ 0,40/kg+7,7%')
    expect(cells[5]).toBe('+R$ 3,60')
    expect(row('Tomate italiano').querySelector('td:last-child [class*="danger"]')).not.toBeNull()
  })

  it('paints the impact green when the price went down', () => {
    mountCard()
    expect(row('Cenoura').querySelector('td:last-child [class*="success"]')!.textContent).toBe('−R$ 1,50')
    expect(row('Cenoura').textContent).toContain('−R$ 0,30/kg')
  })

  it('shows a line without reference with the amber badge and dashes', () => {
    // case 25
    mountCard()
    const cells = [...row('Batata asterix').querySelectorAll('td')].map((td) => td.textContent?.replace(/\s+/g, ' ').trim())
    expect(cells[1]).toBe('10 kg')
    expect(cells[2]).toBe('Sem referência')
    expect(cells[3]).toBe('R$ 4,20/kgR$ 42,00')
    expect(cells[4]).toBe('—')
    expect(cells[5]).toBe('—')
  })

  it('shows what did not come with the reason, and the corrected badge', () => {
    // case 26
    mountCard({ lines: [ARUGULA, analysisLine({ corrected: true, received_without_supplier: true })] })
    const cells = [...row('Rúcula').querySelectorAll('td')].map((td) => td.textContent?.replace(/\s+/g, ' ').trim())
    expect(cells[1]).toBe('Não veio')
    expect(cells[2]).toBe('R$ 2,50/kg')
    expect(cells[3]).toBe('—')
    expect(cells[4]).toBe('Fornecedor sem estoque na semana')
    expect(cells[5]).toBe('fora dos totais')
    expect(row('Tomate italiano').textContent).toContain('Valor corrigido')
    expect(row('Tomate italiano').textContent).toContain('Recebido sem fornecedor')
  })

  it('shows "Sem referência" as the reference of a cancelled line that never had one', () => {
    mountCard({ lines: [{ ...ARUGULA, reference_price: null, estimated_total: null }] })
    expect(row('Rúcula').querySelectorAll('td')[2]!.textContent!.trim()).toBe('Sem referência')
  })

  it('writes the effect of the price in the footer and names the Pedido without a supplier', () => {
    // case 27
    mountCard()
    expect(wrapper!.get('[data-part="order-effect"]').text()).toBe('Os preços subiram R$ 2,10 (+3,0%) neste Pedido')
    wrapper!.unmount()
    mountCard({ order: { ...ANALYSIS_ORDER_1, supplier: null }, lines: [TOMATO, POTATO, CARROT] })
    expect(wrapper!.get('[data-part="order-name"]').text()).toBe('Sem fornecedor')
    expect(wrapper!.get('[data-part="order-count"]').text()).toBe('3 insumos')
  })
})
