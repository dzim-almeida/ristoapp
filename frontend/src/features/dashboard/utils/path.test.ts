import { describe, expect, it } from 'vitest'

import { NOVEMBER_CMV, NOVEMBER_CMV_WITHOUT_SALES } from '../test-support/fixtures'
import type { Cmv } from '../types'
import { pathLines } from './path'

type Sales = NonNullable<Cmv['sales']>

const PATH = NOVEMBER_CMV.path!
const WITHOUT_SALES = NOVEMBER_CMV_WITHOUT_SALES.path!
const sales = (changes: Partial<Sales>): Sales => ({ ...NOVEMBER_CMV.sales!, ...changes })
const POSTING = { id: '00000000-0000-4000-8000-000000000050', code: 'VD-0007', period_start: '2026-11-07', period_end: '2026-11-12' }

describe('pathLines', () => {
  it('has a line per way out of the stock', () => {
    // case 04
    expect(pathLines(PATH, NOVEMBER_CMV.sales).map(({ label, text, color, hatched }) => [label, text, color, hatched])).toEqual([
      ['Vendas', 'R$ 29.600', 'sky', false],
      ['Produção', 'R$ 9.300', 'teal', false],
      ['Perdas registradas', 'R$ 1.500', 'red', false],
      ['Não explicado', 'R$ 2.700', 'red', true],
    ])
  })

  it.each([
    ['never posted', { status: 'never_posted' }, 'Não lançadas', 'O que saiu pelas vendas fica em "Saída sem registro"'],
    ['days missing', { status: 'incomplete', reasons: ['missing_days'], missing_days_count: 4 }, 'Incompletas', 'Faltam vendas de 4 dias. O que saiu por elas fica em "Saída sem registro"'],
    ['one day missing', { status: 'incomplete', reasons: ['missing_days'], missing_days_count: 1 }, 'Incompletas', 'Faltam vendas de 1 dia. O que saiu por elas fica em "Saída sem registro"'],
    ['a posting that crosses', { status: 'incomplete', reasons: ['crossing_posting'], crossing_postings: [POSTING] }, 'Incompletas', 'Um lançamento cobre dois períodos. O que saiu pelas vendas fica em "Saída sem registro"'],
    ['several that cross', { status: 'incomplete', reasons: ['crossing_posting'], crossing_postings: [POSTING, POSTING] }, 'Incompletas', 'As vendas do período estão incompletas. O que saiu por elas fica em "Saída sem registro"'],
    ['another reason', { status: 'incomplete', reasons: ['something_new'] }, 'Incompletas', 'As vendas do período estão incompletas. O que saiu por elas fica em "Saída sem registro"'],
    ['off', { status: 'off' }, 'Não comparadas', 'A comparação com vendas está desligada. O que saiu por elas fica em "Saída sem registro"'],
  ] as const)('says why the sales have no value: %s', (_case, changes, text, hint) => {
    const lines = pathLines(WITHOUT_SALES, sales(changes as Partial<Sales>))

    expect(lines[0]).toMatchObject({ label: 'Vendas', text, hint, amount: null })
    expect(lines.at(-1)).toMatchObject({
      label: 'Saída sem registro', hint: 'Saiu do estoque sem venda, preparo ou perda registrada', text: 'R$ 32.300', color: 'sky', hatched: true,
    }) // prettier-ignore
  })

  it('shows the adjustments only when there are some, even negative', () => {
    // case 05
    const labels = (adjustments: string) => pathLines({ ...PATH, adjustments }, NOVEMBER_CMV.sales).map((line) => line.label)
    expect(labels('0.00')).not.toContain('Ajustes e outras saídas')
    expect(labels('4200.00')[3]).toBe('Ajustes e outras saídas')

    expect(pathLines({ ...PATH, adjustments: '-120.00' }, NOVEMBER_CMV.sales)[3]).toMatchObject({ text: '−R$ 120', color: 'amber' })
  })

  it('explains a negative rest, with and without sales', () => {
    const hint = 'Saiu menos do que o registrado. Revise as fichas e a contagem'

    expect(pathLines({ ...PATH, unexplained: '-400.00' }, NOVEMBER_CMV.sales).at(-1)).toMatchObject({ label: 'Não explicado', text: '−R$ 400', hint })
    expect(pathLines({ ...WITHOUT_SALES, unexplained: '-400.00' }, sales({ status: 'off' })).at(-1)).toMatchObject({ label: 'Saída sem registro', hint })
  })
})
