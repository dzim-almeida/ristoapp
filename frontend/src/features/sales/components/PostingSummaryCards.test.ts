import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import PostingSummaryCards from './PostingSummaryCards.vue'

const coverage = (revenue: string | null, units = '88.0') => ({
  revenue: { covered: '0.00', total: '0.00', percent: revenue },
  units: { covered: '0.000', total: '0.000', percent: units },
})
const counts = { total: 169, linked: 164, ignored: 3, suggested: 1, pending: 1 }

function cards(props: Record<string, unknown>) {
  const wrapper = mount(PostingSummaryCards, {
    props: { manual: false, revenue: '9266.92', counts, coverage: coverage('92.0'), suggested: 1, ignoredValue: 'R$ 0,15', ...props },
  })
  return {
    wrapper,
    list: wrapper.findAllComponents({ name: 'BaseStatCard' }).map((card) => [card.props('label'), card.props('value'), card.props('caption')]),
  }
}

describe('PostingSummaryCards', () => {
  it('says what was read, what is ready, what is to link and what is ignored', () => {
    // Sales 37 §8.5
    const { list, wrapper } = cards({})

    expect(wrapper.get('ul').attributes('aria-label')).toBe('Resumo do relatório')
    expect(list).toEqual([
      ['Faturamento lido', 'R$ 9.266,92', 'Confira com o total do caixa'],
      ['Produtos prontos', 164, '92% do faturamento com ficha ou revenda'],
      ['Produtos a ligar', 2, '1 com sugestão'],
      ['Ignorados', 3, 'R$ 0,15 do faturamento'],
    ])
  })

  it('falls back to the units, to "nothing" and to the products without value', () => {
    // Sales 37 §8.5
    const linked = { total: 3, linked: 3, ignored: 0, suggested: 0, pending: 0 }
    const none = cards({ revenue: null, coverage: coverage(null), counts: linked, suggested: 0, ignoredValue: null }).list
    expect(none).toEqual([
      ['Faturamento lido', '—', 'O arquivo não tem valores'],
      ['Produtos prontos', 3, '88% das unidades com ficha ou revenda'],
      ['Produtos a ligar', 0, 'Tudo ligado'],
      ['Ignorados', 0, 'Nenhum'],
    ])
    expect(cards({ counts: { ...linked, linked: 1, ignored: 2 }, suggested: 0 }).list[2]).toEqual(['Produtos a ligar', 0, 'Nada a ligar'])
    expect(cards({ missing: 1 }).list[0]![2]).toBe('Sem 1 produto')
    expect(cards({ missing: 2 }).list[0]![2]).toBe('Sem 2 produtos')
    expect(cards({ suggested: 0 }).list[2]![2]).toBe('Nenhum com sugestão')
  })

  it('has three cards by hand, never the coverage', () => {
    // Sales 37 · case 12
    const { list } = cards({ manual: true, revenue: null, lines: 2, missingQuantities: 1, consumption: '2104.30', items: 4 })

    expect(list).toEqual([
      ['Faturamento informado', '—', 'Opcional: digite o total do caixa'],
      ['Itens vendidos', 2, '1 sem quantidade'],
      ['Consumo esperado', 'R$ 2.104,30', '4 insumos'],
    ])
  })
})
