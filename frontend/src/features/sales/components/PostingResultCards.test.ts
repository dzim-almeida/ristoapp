import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { postingDetail } from '../fixtures'
import type { PostingDetail } from '../types'
import PostingResultCards from './PostingResultCards.vue'

const cards = (overrides: Partial<PostingDetail> = {}) =>
  mount(PostingResultCards, { props: { posting: postingDetail(overrides) } })
    .findAllComponents({ name: 'BaseStatCard' })
    .map((card) => [card.props('label'), card.props('value'), card.props('caption')])

const noRevenue = { ...postingDetail().coverage, revenue: { covered: '0.00', total: '0.00', percent: null } }

describe('PostingResultCards', () => {
  it('shows the four cards of a file posting', () => {
    // Sales 42 · case 06
    expect(cards()).toEqual([
      ['Faturamento', 'R$ 18.478,00', '92% com ficha ou revenda'],
      ['Consumo esperado', 'R$ 18.432,50', '7 insumos'],
      ['Produtos vendidos', 3, '1 ignorado'],
      ['Período', '7 dias', '03/11 a 09/11/2026'],
    ])
  })

  it('never shows the coverage of a manual entry', () => {
    const manual = cards({ source: 'manual', file: null })

    expect(manual[0]).toEqual(['Faturamento', 'R$ 18.478,00', undefined])
    expect(manual[2]).toEqual(['Produtos vendidos', 3, 'Registro manual'])
    expect(JSON.stringify(manual)).not.toContain('ficha ou revenda')
  })

  it('says when there is no revenue, when it is to be confirmed, and one day', () => {
    expect(cards({ coverage: noRevenue })[0]).toEqual(['Faturamento', '—', 'Sem faturamento'])
    expect(cards({ value_pending: true, missing_value_products: 2 })[0]).toEqual(['Faturamento', 'R$ 18.478,00', 'A confirmar'])
    const oneDay = cards({ period_start: '2026-11-03', period_end: '2026-11-03', products: [] })
    expect(oneDay[2]).toEqual(['Produtos vendidos', 0, 'Nenhum ignorado'])
    expect(oneDay[3]).toEqual(['Período', '1 dia', '03/11/2026'])
  })
})
