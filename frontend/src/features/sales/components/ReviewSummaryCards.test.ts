import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { preview } from '../fixtures'
import type { Preview } from '../types'
import ReviewSummaryCards from './ReviewSummaryCards.vue'

function cards(data: Preview, confirmed = false) {
  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ReviewSummaryCards, { preview: data, confirmed })) })
  return wrapper.findAllComponents({ name: 'BaseStatCard' }).map((card) => [card.props('label'), card.props('value'), card.props('caption')])
}

describe('ReviewSummaryCards', () => {
  it('shows revenue, period, coverage and expected consumption, with no shortfall card', () => {
    // Sales 21 · case 8; Sales 32 §8.4
    expect(cards(preview())).toEqual([
      ['Faturamento', 'R$ 18.478,00', 'Confira com o total do caixa'],
      ['Período', '10 dias', '08/11 a 17/11/2026'],
      ['Cobertura da receita', '92%', '88% das unidades'],
      ['Consumo esperado', 'R$ 18.432,50', '8 insumos'],
    ])
  })

  it('says the revenue is to be confirmed, and that there is none', () => {
    // Sales 32 §8.4
    const missing_value = { count: 2, accepted: 0, products: [] }
    expect(cards(preview({ missing_value }))[0]).toEqual(['Faturamento', 'R$ 18.478,00', 'A confirmar: 2 produtos sem valor'])
    expect(cards(preview({ missing_value }), true)[0]![2]).toBe('Confira com o total do caixa')
    expect(cards(preview({ missing_value: { ...missing_value, count: 1 } }))[0]![2]).toBe('A confirmar: 1 produto sem valor')
    const none = { covered: '0.00', total: '0.00', percent: null }
    expect(cards(preview({ coverage: { ...preview().coverage, revenue: none } }))[0]).toEqual(['Faturamento', '—', 'Sem valor de venda'])
  })

  it('adds FICHAS INATIVAS only when a recipe is inactive', () => {
    // Sales 21 · case 8
    const warnings: Preview['warnings'] = [
      { code: 'RECIPE_INACTIVE', name: 'Pizza Quatro Queijos G' },
      { code: 'RECIPE_INACTIVE', name: 'Executivo de Tilápia' },
      { code: 'ITEM_INACTIVE', name: 'Suco de laranja 300 ml' },
    ]

    expect(cards(preview({ warnings })).at(-1)).toEqual(['Fichas inativas', 2, 'contam mesmo assim'])
    expect(cards(preview({ warnings: [{ code: 'ITEM_INACTIVE', name: 'Suco de laranja 300 ml' }] }))).toHaveLength(4)
  })
})
