import { describe, expect, it } from 'vitest'

import type { CycleSales } from '../schemas/cmv.schema'
import { CT0036_END, CT0041_END, CYCLE_SALES, SALES_DAY } from '../test-support/fixtures'
import { crossingDeadline, rangesText, salesDayLabel, salesDayOptions, salesReasonLines, salesReasonShort } from './sales'

const POSTING = { id: 'p-4', code: 'VD-2026-004', period_start: '2026-11-03', period_end: '2026-11-09' }
const OTHER = { id: 'p-7', code: 'VD-2026-007', period_start: '2026-11-09', period_end: '2026-11-09' }

const sales = (overrides: Partial<CycleSales> = {}): CycleSales => ({ ...CYCLE_SALES, start: '2026-11-01', end: '2026-11-07', reasons: [], covered_percent: null, ...overrides })
/** A reason line as one string, with the codes where the links are. */
const texts = (value: CycleSales) => salesReasonLines(value, CT0041_END.execution.id).map((line) => line.parts.map((part) => (typeof part === 'string' ? part : part.code)).join(''))
const actions = (value: CycleSales) => salesReasonLines(value, CT0041_END.execution.id).flatMap((line) => line.actions)

describe('the options of the last day of sales (Stock-Count 61 · case 01)', () => {
  it('lists every day between the limits, the newest first, with the suggested one marked', () => {
    expect(salesDayOptions({ ...SALES_DAY, earliest: '2026-11-22', latest: '2026-11-24', suggested: '2026-11-23' })).toEqual([
      { value: '2026-11-24', label: 'Ter 24/11/2026' },
      { value: '2026-11-23', label: 'Seg 23/11/2026 (sugerido)' },
      { value: '2026-11-22', label: 'Dom 22/11/2026' },
    ])
    expect(salesDayLabel('2026-11-24')).toBe('Ter 24/11/2026')
  })

  it('keeps the 60 newest of a long span, always with the suggested and the confirmed', () => {
    const options = salesDayOptions({ ...SALES_DAY, earliest: '2026-07-01', latest: '2026-11-24', suggested: '2026-08-02', confirmed: '2026-07-10' })
    expect(options).toHaveLength(62)
    expect(options[0]!.value).toBe('2026-11-24')
    expect(options[59]!.value).toBe('2026-09-26')
    expect(options.slice(60).map((option) => option.value)).toEqual(['2026-08-02', '2026-07-10'])
  })
})

describe('the reasons of a cycle without CMV % (Stock-Count 61 · cases 02 and 03)', () => {
  it('names the closings without a confirmed day, with an action for each', () => {
    const one = sales({ reasons: ['sales_day_unconfirmed'], unconfirmed_closings: [CT0041_END.execution] })
    expect(texts(one)).toEqual(['Dia de vendas não confirmado em CT-0041.'])
    expect(actions(one)).toEqual([{ kind: 'confirm-day', executionId: CT0041_END.execution.id, label: 'Confirmar o dia' }])
    const two = sales({ reasons: ['sales_day_unconfirmed'], unconfirmed_closings: [CT0036_END.execution, CT0041_END.execution] })
    expect(texts(two)).toEqual(['Dia de vendas não confirmado em CT-0036 e CT-0041.'])
    // Two buttons with the same text would not tell which closing each opens
    expect(actions(two).map((action) => action.label)).toEqual(['Confirmar o dia de CT-0036', 'Confirmar o dia de CT-0041'])
  })

  it('writes each reason with what to do', () => {
    const value = sales({
      reasons: ['empty_window', 'crossing_posting', 'missing_days', 'unconfirmed_overlap', 'missing_value', 'no_revenue'],
      crossing_postings: [POSTING],
      missing_days: [{ start: '2026-11-03', end: '2026-11-03' }, { start: '2026-11-05', end: '2026-11-07' }],
      overlaps: [{ first: POSTING, second: OTHER }],
      postings_without_value: [POSTING],
    })
    expect(texts(value)).toEqual([
      'Não há nenhum dia de venda entre os dois fechamentos.',
      'O lançamento VD-2026-004 (03/11 a 09/11/2026) atravessa o fechamento. Lance as vendas em períodos que terminem no dia 07/11/2026.',
      'Faltam vendas de 03/11, 05/11 a 07/11.',
      'VD-2026-004 e VD-2026-007 têm dias em comum. Confirme que são vendas diferentes ou cancele um deles.',
      'VD-2026-004 não tem valor de venda. Cancele e lance de novo com o valor.',
      'Todos os dias do ciclo estão marcados como sem vendas: não há faturamento para comparar.',
    ])
    expect(actions(value)).toEqual([
      { kind: 'check-day', executionId: CT0041_END.execution.id, label: 'Conferir o dia' },
      { kind: 'new-posting', label: 'Lançar vendas' },
      { kind: 'closed-days', label: 'Marcar dia sem vendas' },
    ])
    // The codes of the postings are the links
    expect(salesReasonLines(value, 'x')[1]!.parts[1]).toEqual({ code: 'VD-2026-004', postingId: 'p-4' })
  })

  it('shows five postings or pairs and how many are left', () => {
    const many = Array.from({ length: 7 }, (_, index) => ({ ...POSTING, id: `p-${index}`, code: `VD-2026-10${index}` }))
    const value = sales({ reasons: ['missing_value'], postings_without_value: many })
    expect(texts(value)).toHaveLength(6)
    expect(texts(value)[5]).toBe('e mais 2')
  })

  it('has the general text for a reason it does not know or that came without its detail, and for none', () => {
    const general = 'Não foi possível comparar com as vendas deste ciclo.'
    expect(texts(sales({ reasons: ['future_reason'] }))).toEqual([general])
    expect(texts(sales({ reasons: ['missing_days'], missing_days: [] }))).toEqual([general])
    expect(texts(sales({ reasons: [] }))).toEqual([general])
  })

  it('has a short text for each reason', () => {
    expect(
      ['sales_day_unconfirmed', 'empty_window', 'crossing_posting', 'missing_days', 'unconfirmed_overlap', 'missing_value', 'no_revenue', 'other'].map(salesReasonShort),
    ).toEqual(['Dia não confirmado', 'Sem dia de venda', 'Lançamento atravessa', 'Faltam vendas', 'Período repetido', 'Lançamento sem valor', 'Sem faturamento', 'Sem comparação'])
  })

  it('cites the last day of sales of the closing the posting crosses', () => {
    const window = sales({ start: '2026-11-09', end: '2026-11-15' })
    // Passes the end of the window: the final closing
    expect(crossingDeadline(window, { ...POSTING, period_start: '2026-11-14', period_end: '2026-11-17' })).toBe('2026-11-15')
    // Starts before the window: the opening closing, whose day is the one before the start
    expect(crossingDeadline(window, { ...POSTING, period_start: '2026-11-07', period_end: '2026-11-10' })).toBe('2026-11-08')
    expect(crossingDeadline(sales({ start: null, end: null }), POSTING)).toBeNull()
  })

  it('writes ranges of days', () => {
    expect(rangesText([{ start: '2026-11-03', end: '2026-11-03' }])).toBe('03/11')
  })
})

describe('a revenue to be confirmed (Stock-Count 64)', () => {
  const many = (count: number) => Array.from({ length: count }, (_, index) => ({ ...POSTING, id: `p-${index}`, code: `VD-2026-10${index}` }))

  it('asks for the confirmation in each posting, linked by its code', () => {
    // Stock-Count 64 · case 01
    const value = sales({ reasons: ['incomplete_value'], postings_incomplete_value: [POSTING] })
    expect(texts(value)).toEqual(['VD-2026-004 tem produtos sem valor de venda. Confirme o faturamento no lançamento.'])
    expect(salesReasonLines(value, 'x')[0]!.parts[0]).toEqual({ code: 'VD-2026-004', postingId: 'p-4' })
    expect(actions(value)).toEqual([])

    const seven = sales({ reasons: ['incomplete_value'], postings_incomplete_value: many(7) })
    expect(texts(seven)).toHaveLength(6)
    expect(texts(seven)[5]).toBe('e mais 2')
    expect(salesReasonShort('incomplete_value')).toBe('Faturamento a confirmar')
  })

  it('has the general text when an older API sends the reason without the postings', () => {
    // Stock-Count 64 · case 02
    expect(texts(sales({ reasons: ['incomplete_value'], postings_incomplete_value: [] }))).toEqual([
      'Não foi possível comparar com as vendas deste ciclo.',
    ])
  })
})
