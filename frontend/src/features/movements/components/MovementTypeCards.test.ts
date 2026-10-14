import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import MovementTypeCards from './MovementTypeCards.vue'

describe('MovementTypeCards', () => {
  it('shows the four types with "Entrada" chosen at the start', () => {
    // Transactions 06 · case 06
    const wrapper = mount(MovementTypeCards, { props: { modelValue: 'purchase' } })

    const cards = wrapper.findAll('[role="radio"]')
    expect(cards.map((card) => card.text())).toEqual([
      'EntradaRecebimento / Compra',
      'SaídaConsumo / Requisição',
      'PerdaValidade / Descarte',
      'AjusteBalanço de inventário',
    ])
    expect(cards[0]!.attributes('aria-checked')).toBe('true')
  })
})
