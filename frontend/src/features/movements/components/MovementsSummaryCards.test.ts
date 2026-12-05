import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { SUMMARY } from '../fixtures'
import MovementsSummaryCards from './MovementsSummaryCards.vue'

const cards = (props: Record<string, unknown>) =>
  mount(MovementsSummaryCards, { props: { summary: SUMMARY, loading: false, error: false, ...props } })
    .findAll('li')
    .map((card) => card.text())

describe('MovementsSummaryCards', () => {
  it('shows the four cards of the period with the J01 labels', () => {
    // Transactions 05 · case 08; labels of Transactions 20 §5.1
    const [purchases, outgoing, waste, reversals] = cards({})

    expect(purchases).toContain('Entradas no mês')
    expect(purchases).toContain('compras recebidas')
    expect(purchases).toContain('R$ 1.500,00')
    expect(outgoing).toContain('Saídas no mês')
    expect(outgoing).toContain('contagem, etiqueta e OP')
    expect(outgoing).toContain('R$ 899,00')
    expect(waste).toContain('Descartes no mês')
    expect(waste).toContain('lotes descartados')
    expect(waste).toContain('R$ 50,00')
    expect(reversals).toContain('Estornos')
    expect(reversals).toContain('no mês')
    expect(reversals).toContain('12 estornos')
  })

  it.each([
    ['mes', 'no mês'],
    ['hoje', 'hoje'],
    ['7-dias', 'em 7 dias'],
    ['personalizado', 'no período'],
    ['painel', 'no período'],
  ] as const)('says the chosen period %s in the labels ("%s")', (period, suffix) => {
    // Transactions 21 · case 12
    const [purchases, outgoing, waste, reversals] = cards({ period })

    expect(purchases).toContain(`Entradas ${suffix}`)
    expect(outgoing).toContain(`Saídas ${suffix}`)
    expect(waste).toContain(`Descartes ${suffix}`)
    expect(reversals.endsWith(suffix)).toBe(true)
  })

  it('agrees one reversal and keeps the sign of a negative card', () => {
    // Transactions 05 · case 08
    const [purchases, , , reversals] = cards({ summary: { ...SUMMARY, purchases_value: '-1500.00', reversals_count: 1 } })

    expect(purchases).toContain('-R$ 1.500,00')
    expect(reversals).toContain('1 estorno')
  })

  it('shows "—" when the cards fail', () => {
    expect(cards({ summary: null, error: true }).every((card) => card.includes('—'))).toBe(true)
  })
})

describe('MovementsSummaryCards in the Figma look (Transactions 10)', () => {
  it('paints the entries green and keeps the four cards in one row at 1280 px', () => {
    // Transactions 10 · case 02
    const wrapper = mount(MovementsSummaryCards, { props: { summary: SUMMARY, loading: false, error: false } })

    const tones = wrapper.findAllComponents({ name: 'BaseStatCard' }).map((card) => card.props('tone'))
    expect(tones).toEqual(['success', 'neutral', 'brand', 'neutral'])
    expect(wrapper.get('[data-part="summary"]').classes()).toContain('@4xl:grid-cols-4')
  })
})
