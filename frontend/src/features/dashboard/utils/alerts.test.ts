import { beforeEach, describe, expect, it, vi } from 'vitest'

import { NOVEMBER_CMV, NOVEMBER_PERIODS, OPEN_PERIODS } from '../test-support/fixtures'
import type { Cmv, SelectedPeriod } from '../types'
import { periodAlerts } from './alerts'

type Sales = NonNullable<Cmv['sales']>

const NOVEMBER = NOVEMBER_PERIODS.selected
const id = (n: number) => `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`
const posting = (n: number, start = '2026-11-10', end = '2026-11-16') => ({ id: id(n), code: `VD-2026-00${n}`, period_start: start, period_end: end })

const incomplete = (reason: string, gaps: Partial<Sales> = {}): Sales => ({
  ...NOVEMBER_CMV.sales!,
  status: 'incomplete',
  reasons: [reason],
  ...gaps,
})
const salesAlert = (sales: Sales) => periodAlerts(NOVEMBER, sales)[0]!
const count = (n: number, day: string, missing: number) => ({ id: id(n), code: `CT-000${n}`, day, missing_items: missing })
const withExcluded = (excluded: SelectedPeriod['excluded']) => periodAlerts({ ...NOVEMBER, excluded }, NOVEMBER_CMV.sales)

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
})

describe('periodAlerts', () => {
  it('says what an open cycle and a first count still lack', () => {
    // case 04
    expect(periodAlerts(OPEN_PERIODS.selected, null)).toEqual([
      {
        key: 'open',
        tone: 'neutral',
        title: 'Dados desde 03/12',
        lines: ['Este ciclo ainda não fechou. Compras, vendas e perdas são parciais, e o CMV aparece depois da próxima contagem completa.'],
      },
    ])
    expect(periodAlerts({ ...OPEN_PERIODS.selected, stage: 'first_count' }, null)).toEqual([
      { key: 'first_count', tone: 'neutral', title: 'Esta é a sua primeira contagem completa', lines: ['O CMV começa a ser calculado na próxima.'] },
    ])
  })

  it('names the cycles left out and the counts that left them out', () => {
    const stretch = { cycles: 2, start_day: '2026-10-26', end_day: '2026-12-03', counts: [count(3, '2026-11-09', 3)] }

    expect(withExcluded([stretch])[0]).toEqual({
      key: 'excluded',
      tone: 'warning',
      title: 'Dois ciclos ficaram fora dos dados',
      lines: ['De 26/10 a 03/12: 3 insumos não foram contados em 09/11.'],
      action: { label: 'Ver contagem', name: 'contagem-resultado', params: { executionId: id(3) } },
    })
    expect(withExcluded([{ ...stretch, cycles: 1, counts: [count(3, '2026-11-09', 1)] }])[0]).toMatchObject({
      title: 'Um ciclo ficou fora dos dados',
      lines: ['De 26/10 a 03/12: 1 insumo não foi contado em 09/11.'],
    })
  })

  it('writes one line per stretch and opens the newest incomplete count', () => {
    const [alert] = withExcluded([
      { cycles: 2, start_day: '2026-09-01', end_day: '2026-10-01', counts: [count(1, '2026-09-15', 2)] },
      { cycles: 2, start_day: '2026-10-26', end_day: '2026-12-03', counts: [count(3, '2026-11-09', 3), count(4, '2026-12-03', 1)] },
    ])

    expect(alert).toMatchObject({
      title: '4 ciclos ficaram fora dos dados',
      lines: [
        'De 01/09 a 01/10: 2 insumos não foram contados em 15/09.',
        'De 26/10 a 03/12: 3 insumos não foram contados em 09/11 e 1 insumo não foi contado em 03/12.',
      ],
      action: { params: { executionId: id(4) } },
    })
  })

  const CMV_HIDDEN = 'o CMV % e o gasto acima do previsto'
  it.each([
    [
      'missing_days',
      { missing_days_count: 4, missing_days: [{ start: '2026-11-10', end: '2026-11-13' }] },
      'Faltam vendas de 4 dias: 10/11 a 13/11',
      'O CMV % e o gasto acima do previsto aparecem quando todas forem lançadas.',
      { label: 'Lançar estes dias', name: 'vendas-novo', query: { de: '2026-11-10', ate: '2026-11-13' } },
    ],
    [
      'missing_days',
      { missing_days_count: 1, missing_days: [{ start: '2026-11-10', end: '2026-11-10' }] },
      'Faltam vendas de 1 dia: 10/11',
      'O CMV % e o gasto acima do previsto aparecem quando todas forem lançadas.',
      { label: 'Lançar este dia', name: 'vendas-novo', query: { de: '2026-11-10', ate: '2026-11-10' } },
    ],
    [
      'missing_days',
      { missing_days_count: 5, missing_days: [{ start: '2026-10-29', end: '2026-10-29' }, { start: '2026-11-10', end: '2026-11-13' }] },
      'Faltam vendas de 5 dias: 29/10 e 10/11 a 13/11',
      'O CMV % e o gasto acima do previsto aparecem quando todas forem lançadas.',
      { label: 'Lançar 29/10', name: 'vendas-novo', query: { de: '2026-10-29', ate: '2026-10-29' } },
    ],
    [
      'missing_days',
      {
        missing_days_count: 6,
        missing_days: ['2026-11-01', '2026-11-03', '2026-11-05', '2026-11-07', '2026-11-09', '2026-11-11'].map((day) => ({ start: day, end: day })),
      },
      'Faltam vendas de 6 dias: 01/11, 03/11, 05/11 e mais 3 períodos',
      'O CMV % e o gasto acima do previsto aparecem quando todas forem lançadas.',
      { label: 'Lançar 01/11', name: 'vendas-novo', query: { de: '2026-11-01', ate: '2026-11-01' } },
    ],
    [
      'missing_days',
      { missing_days_count: 2, missing_days: [] },
      'Faltam vendas de 2 dias',
      'O CMV % e o gasto acima do previsto aparecem quando todas forem lançadas.',
      { label: 'Lançar vendas', name: 'vendas-novo' },
    ],
    [
      'sales_day_unconfirmed',
      { unconfirmed_closings: [{ id: id(2), code: 'CT-0021' }] },
      'Falta confirmar o último dia de vendas',
      `Confirme em CT-0021. Depois disso, ${CMV_HIDDEN} aparecem.`,
      { label: 'Confirmar o dia', name: 'contagem-resultado', params: { executionId: id(2) }, state: { action: 'sales-day' } },
    ],
    [
      'empty_window',
      {},
      'Não há dia de vendas entre duas contagens',
      `Confira o último dia de vendas de cada uma. Sem isso, ${CMV_HIDDEN} não aparecem.`,
      { label: 'Ver CMV por período', name: 'contagem-cmv' },
    ],
    [
      'unconfirmed_overlap',
      { overlaps: [{ first: posting(4), second: posting(7) }] },
      'Dois lançamentos de vendas têm dias em comum',
      'VD-2026-004 e VD-2026-007. Confirme que são vendas diferentes ou cancele um deles.',
      { label: 'Ver lançamento', name: 'vendas-lancamento', params: { postingId: id(7) } },
    ],
    [
      'missing_value',
      { postings_without_value: [posting(4)] },
      'Um lançamento está sem valor de venda',
      'VD-2026-004 não tem valor em R$. Por isso, o CMV % não aparece. O gasto acima do previsto continua.',
      { label: 'Ver lançamento', name: 'vendas-lancamento', params: { postingId: id(4) } },
    ],
    [
      'incomplete_value',
      { postings_incomplete_value: [posting(4)] },
      'Um lançamento tem faturamento a confirmar',
      'VD-2026-004 tem produtos sem valor de venda. Confirme o faturamento no lançamento para ver o CMV %.',
      { label: 'Ver lançamento', name: 'vendas-lancamento', params: { postingId: id(4) } },
    ],
    ['no_revenue', {}, 'Não houve vendas no período', 'Todos os dias estão marcados como sem vendas. Por isso, o CMV % não aparece.', undefined],
    [
      'a_new_reason',
      {},
      'As vendas do período estão incompletas',
      'O CMV % e o gasto acima do previsto não aparecem.',
      { label: 'Ver CMV por período', name: 'contagem-cmv' },
    ],
  ] as const)('explains %s', (reason, gaps, title, line, action) => {
    const alert = salesAlert(incomplete(reason, gaps as unknown as Partial<Sales>))

    expect(alert).toEqual({ key: 'sales', tone: 'warning', title, lines: [line], ...(action ? { action } : {}) })
  })

  it('says which end of the period a posting crosses', () => {
    // case 05
    const crossing = (...postings: ReturnType<typeof posting>[]) => salesAlert(incomplete('crossing_posting', { crossing_postings: postings }))
    const hidden = 'Por isso, o CMV % e o gasto acima do previsto não aparecem.'

    expect(crossing(posting(9, '2026-12-01', '2026-12-06'))).toMatchObject({
      title: 'Um lançamento de vendas cobre dias de dois períodos',
      lines: [`Ele vai de 01/12 a 06/12, e o período termina em 03/12. ${hidden}`],
      action: { label: 'Ver lançamento', params: { postingId: id(9) } },
    })
    expect(crossing(posting(8, '2026-10-20', '2026-10-28')).lines).toEqual([`Ele vai de 20/10 a 28/10, e o período começa em 26/10. ${hidden}`])
    // It crosses the count between two cycles of the period: neither end
    expect(crossing(posting(6, '2026-11-07', '2026-11-12')).lines).toEqual([`Ele vai de 07/11 a 12/11. ${hidden}`])
  })

  it('joins several postings, up to three codes', () => {
    const many = [posting(1), posting(2), posting(3), posting(4), posting(5)]

    expect(salesAlert(incomplete('missing_value', { postings_without_value: many.slice(0, 3) }))).toMatchObject({
      title: '3 lançamentos estão sem valor de venda',
      lines: ['VD-2026-001, VD-2026-002 e VD-2026-003 não têm valor em R$. Por isso, o CMV % não aparece. O gasto acima do previsto continua.'],
      action: { params: { postingId: id(1) } },
    })
    expect(salesAlert(incomplete('incomplete_value', { postings_incomplete_value: many }))).toMatchObject({
      title: '5 lançamentos têm faturamento a confirmar',
      lines: ['VD-2026-001, VD-2026-002, VD-2026-003 e mais 2 têm produtos sem valor de venda. Confirme o faturamento nos lançamentos para ver o CMV %.'],
    })
    expect(salesAlert(incomplete('crossing_posting', { crossing_postings: many.slice(0, 2) }))).toMatchObject({
      title: '2 lançamentos de vendas cobrem dias de dois períodos',
      lines: ['VD-2026-001 e VD-2026-002. Por isso, o CMV % e o gasto acima do previsto não aparecem.'],
    })
    expect(salesAlert(incomplete('sales_day_unconfirmed', { unconfirmed_closings: [{ id: id(1), code: 'CT-0018' }, { id: id(2), code: 'CT-0021' }] })).lines[0]).toContain('Confirme em CT-0018 e CT-0021.')
  })

  it('shows only the first reason of the sales, after the cycles left out', () => {
    const excluded = [{ cycles: 1, start_day: '2026-10-26', end_day: '2026-11-09', counts: [count(3, '2026-11-09', 3)] }]
    const sales = incomplete('missing_days', { reasons: ['missing_days', 'missing_value'], missing_days_count: 2 })

    expect(periodAlerts({ ...NOVEMBER, excluded }, sales).map((alert) => alert.key)).toEqual(['excluded', 'sales'])
  })

  it.each(['never_posted', 'off', 'complete'] as const)('has no sales alert when the sales are %s', (status) => {
    // case 06
    expect(periodAlerts(NOVEMBER, { ...NOVEMBER_CMV.sales!, status, reasons: [] })).toEqual([])
  })
})
