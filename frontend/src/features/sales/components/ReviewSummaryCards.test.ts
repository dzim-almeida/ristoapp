import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { preview } from '../fixtures'
import type { Preview } from '../types'
import ReviewSummaryCards from './ReviewSummaryCards.vue'

function cards(data: Preview) {
  const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ReviewSummaryCards, { preview: data })) })
  return wrapper.findAllComponents({ name: 'BaseStatCard' }).map((card) => [card.props('label'), card.props('value'), card.props('caption')])
}

describe('ReviewSummaryCards', () => {
  it('shows period, coverage and expected consumption, with no shortfall card', () => {
    // Sales 21 · case 8
    expect(cards(preview())).toEqual([
      ['Período', '10 dias', '08/11 a 17/11/2026'],
      ['Cobertura da receita', '92%', '88% das unidades'],
      ['Consumo esperado', 'R$ 18.432,50', '8 insumos'],
    ])
  })

  it('adds FICHAS INATIVAS only when a recipe is inactive', () => {
    // Sales 21 · case 8
    const warnings: Preview['warnings'] = [
      { code: 'RECIPE_INACTIVE', name: 'Pizza Quatro Queijos G' },
      { code: 'RECIPE_INACTIVE', name: 'Executivo de Tilápia' },
      { code: 'ITEM_INACTIVE', name: 'Suco de laranja 300 ml' },
    ]

    expect(cards(preview({ warnings })).at(-1)).toEqual(['Fichas inativas', 2, 'contam mesmo assim'])
    expect(cards(preview({ warnings: [{ code: 'ITEM_INACTIVE', name: 'Suco de laranja 300 ml' }] }))).toHaveLength(3)
  })
})
