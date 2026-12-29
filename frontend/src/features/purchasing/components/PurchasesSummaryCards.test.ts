import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import { BaseSkeleton, BaseStatCard } from '@/shared/components'

import PurchasesSummaryCards from './PurchasesSummaryCards.vue'

const SUMMARY = { month: '2026-12-01', placed_count: 14, purchased_total: '18450.80', awaiting_receipt_count: 3, draft_count: 2 }

let wrapper: VueWrapper | undefined
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

const mountCards = (props: Record<string, unknown>) => (wrapper = mount(PurchasesSummaryCards, { props }))
const cards = () => wrapper!.findAll('dl').map((each) => [each.get('dt').text(), each.get('dd').text()])

describe('PurchasesSummaryCards (Purchasing 18 §9.3)', () => {
  it('shows the four numbers of the month in the order of the frame', () => {
    // case 12
    mountCards({ summary: SUMMARY })

    expect(cards()).toEqual([
      ['Valor de compras no mês', 'R$ 18.450,80'],
      ['Compras concluídas', '14'],
      ['Aguardando recebimento', '3'],
      ['Rascunhos abertos', '2'],
    ])
  })

  it('colors the icon of each card: green for the value, amber for the awaiting ones, gray for the rest', () => {
    mountCards({ summary: SUMMARY })

    expect(wrapper!.findAllComponents(BaseStatCard).map((card) => card.props('tone'))).toEqual(['success', 'neutral', 'amber', 'neutral'])
  })

  it('has no caption and no link on any card (Q-F3 B)', () => {
    // case 13
    mountCards({ summary: SUMMARY })

    expect(wrapper!.find('[data-part="caption"]').exists()).toBe(false)
    expect(wrapper!.find('a').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('dezembro')
  })

  it('shows a skeleton in place of each value while loading', () => {
    // case 14
    mountCards({ loading: true })

    expect(wrapper!.findAllComponents(BaseSkeleton)).toHaveLength(4)
    expect(wrapper!.text()).not.toContain('R$')
  })

  it('shows a dash on each card on error and "Tentar novamente" asks to read again', async () => {
    // case 15
    mountCards({ error: true })

    expect(cards().map((each) => each[1])).toEqual(['—', '—', '—', '—'])
    expect(wrapper!.text()).toContain('Não foi possível carregar os números do mês.')
    await wrapper!.get('button').trigger('click')
    expect(wrapper!.emitted('retry')).toHaveLength(1)
  })
})
