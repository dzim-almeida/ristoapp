import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { FOUR_CYCLES, NOVEMBER_CMV, NOVEMBER_CMV_WITHOUT_SALES, THREE_MONTHS } from '../test-support/fixtures'
import { aboveForecast, cmvOfRevenue, cycleGap, type CycleResult, resultColumns, resultGroups, resultLines, resultNotes, type Results, resultSummary } from './results'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
})
afterEach(() => {
  vi.useRealTimers()
})

const LAST = FOUR_CYCLES.cycles.at(-1)!
const BEFORE_LAST = FOUR_CYCLES.cycles.at(-2)!
const POSTING = { id: LAST.count.id, code: 'VD-2026-004', period_start: '2026-12-01', period_end: '2026-12-06' }
const withoutSales = (reason: string, extra: Partial<NonNullable<CycleResult['sales']>> = {}): CycleResult => ({
  ...LAST, cmv_percent: null, forecast_percent: null, above_forecast_percent: null, sales: { ...LAST.sales!, reasons: [reason], ...extra },
}) // prettier-ignore
const excluded = (cycle: CycleResult, at: CycleResult): CycleResult => ({
  ...cycle, cmv: null, cmv_percent: null, forecast_percent: null, above_forecast_percent: null, excluded: true, sales: null, missing_at: { ...at.count, missing_items: 3 },
}) // prettier-ignore

describe('cycleGap', () => {
  // case 06
  it.each<[string, CycleResult, string, string]>([
    ['its final count is incomplete', excluded(BEFORE_LAST, BEFORE_LAST), '3 insumos não contados em 09/11', 'Incompleta'],
    ['it starts at an incomplete count', excluded(LAST, BEFORE_LAST), 'Começa na contagem incompleta', 'Fora dos dados'],
    ['missing_days', withoutSales('missing_days', { missing_days: [{ start: '2026-11-29', end: '2026-12-01' }, { start: '2026-12-03', end: '2026-12-03' }] }), 'Faltam vendas de 4 dias', 'Faltam vendas'],
    ['crossing_posting, at the end', withoutSales('crossing_posting', { crossing_postings: [POSTING] }), 'Um lançamento cruza o fim do período', 'Lançamento cruza'],
    ['crossing_posting, at the start', withoutSales('crossing_posting', { crossing_postings: [{ ...POSTING, period_start: '2026-11-07', period_end: '2026-11-12' }] }), 'Um lançamento cruza o começo do período', 'Lançamento cruza'],
    ['sales_day_unconfirmed', withoutSales('sales_day_unconfirmed'), 'Dia de vendas não confirmado', 'Dia não confirmado'],
    ['empty_window', withoutSales('empty_window'), 'Sem dia de vendas entre as contagens', 'Sem dia de venda'],
    ['unconfirmed_overlap', withoutSales('unconfirmed_overlap'), 'Dois lançamentos com dias em comum', 'Período repetido'],
    ['missing_value', withoutSales('missing_value'), 'Um lançamento está sem valor', 'Lançamento sem valor'],
    ['incomplete_value', withoutSales('incomplete_value'), 'Faturamento a confirmar', 'Faturamento a confirmar'],
    ['no_revenue', withoutSales('no_revenue'), 'Nenhuma venda no ciclo', 'Sem faturamento'],
    ['a new reason', withoutSales('stolen_by_aliens'), 'Vendas incompletas', 'Sem comparação'],
  ])('says why a cycle has no CMV %% (%s)', (_name, cycle, text, short) => {
    expect(cycleGap(cycle)).toEqual({ text, short })
  }) // prettier-ignore

  it('puts the count before the sales', () => {
    expect(cycleGap({ ...withoutSales('missing_days'), excluded: true, missing_at: { ...LAST.count, missing_items: 1 } })).toEqual({
      text: '1 insumo não contado em 03/12', short: 'Incompleta',
    }) // prettier-ignore
  })

  it('has nothing to say of a cycle with a CMV %', () => {
    expect(cycleGap(LAST)).toBeNull()
  })
})

describe('aboveForecast', () => {
  it('writes both sides of the forecast, and nothing without it', () => {
    // case 08
    expect([aboveForecast('10.7'), aboveForecast('0.0'), aboveForecast('-3.1'), aboveForecast(null)]).toEqual(['10,7% do CMV', '0,0% do CMV', '3,1% abaixo', '—'])
  })
})

describe('resultLines', () => {
  const names = (results: Results, period?: Parameters<typeof resultLines>[1]) => resultLines(results, period).map(({ name, detail }) => `${name} | ${detail}`)

  it('lists the cycles of the period, the newest first, without the ones before it', () => {
    // case 12
    expect(names(FOUR_CYCLES)).toEqual(['CT-0021 · 03/12 | 09/11 a 03/12', 'CT-0018 · 09/11 | 26/10 a 09/11'])
  })

  it('opens each month with its sum, and ends with the total', () => {
    // case 07
    expect(names(THREE_MONTHS)).toEqual([
      'Novembro | 2 ciclos', 'CT-0021 · 03/12 | 09/11 a 03/12', 'CT-0018 · 09/11 | 26/10 a 09/11',
      'Outubro | 2 ciclos', 'CT-0015 · 26/10 | 12/10 a 26/10', 'CT-0012 · 12/10 | 28/09 a 12/10',
      'Setembro | 2 ciclos', 'CT-0009 · 28/09 | 14/09 a 28/09', 'CT-0006 · 14/09 | 31/08 a 14/09',
      'Total | 6 ciclos',
    ]) // prettier-ignore
    expect(names(THREE_MONTHS, 'year').at(-1)).toBe('Total do ano | 6 ciclos')
  })

  it('has no total with a single cycle', () => {
    expect(names({ ...FOUR_CYCLES, cycles: FOUR_CYCLES.cycles.slice(2), months: [] })).toHaveLength(2)
    expect(names({ ...FOUR_CYCLES, cycles: [LAST] })).toEqual(['CT-0021 · 03/12 | 09/11 a 03/12'])
  })

  it('names a month whose cycles were all left out', () => {
    const cycles = THREE_MONTHS.cycles.map((cycle) => (cycle.month === '2026-10' ? excluded(cycle, cycle) : cycle))
    const months = THREE_MONTHS.months.filter(({ month }) => month !== '2026-10')

    expect(names({ ...THREE_MONTHS, cycles, months })).toContain('Outubro | sem ciclo')
  })

  it('does not group when only one month has a closed cycle', () => {
    const cycles = THREE_MONTHS.cycles.slice(2).map((cycle) => (cycle.month === '2026-10' ? excluded(cycle, cycle) : cycle))

    expect(names({ ...THREE_MONTHS, cycles, months: [] })).toHaveLength(4)
  })

  it('says the reason where the comparison is missing, and keeps a comparison that exists', () => {
    const line = (cycle: CycleResult) => resultLines({ ...FOUR_CYCLES, cycles: [cycle] })[0]!

    expect(line(withoutSales('missing_days')).above).toEqual({ text: 'Faltam vendas', muted: true })
    // Without the revenue there is still what the recipes expected
    expect(line({ ...withoutSales('missing_value'), above_forecast_percent: '9.5' }).above).toEqual({ text: '9,5% do CMV', muted: false })
  })

  it('lists every month when the chart goes by month, so the lines add up to the total', () => {
    const months = ['06', '07', '08', '09', '10', '11'].map((month) => ({ ...THREE_MONTHS.months[0]!, month: `2026-${month}` }))
    const results: Results = { ...THREE_MONTHS, chart_by: 'month', cycles: [], months }

    expect(names(results, 'year')).toEqual(['Novembro | 2 ciclos', 'Outubro | 2 ciclos', 'Setembro | 2 ciclos', 'Agosto | 2 ciclos', 'Julho | 2 ciclos', 'Junho | 2 ciclos', 'Total do ano | 6 ciclos']) // prettier-ignore
  })

  it('stops at twelve months, and says so', () => {
    const months = Array.from({ length: 14 }, (_, index) => ({ ...THREE_MONTHS.months[0]!, month: `${index < 2 ? 2025 : 2026}-${String(index < 2 ? index + 11 : index - 1).padStart(2, '0')}` }))
    const results: Results = { ...THREE_MONTHS, chart_by: 'month', cycles: [], months }

    expect(names(results)).toHaveLength(13)
    expect(names(results)[11]).toBe('Janeiro | 2 ciclos')
    const note = 'A tabela mostra os 12 meses mais novos. O total soma todos.'
    expect(resultNotes(results, NOVEMBER_CMV.sales)).toEqual([note])
    expect(resultNotes({ ...results, chart_unit: 'money' }, null)).toEqual([note])
    expect(resultNotes({ ...results, months: months.slice(2) }, NOVEMBER_CMV.sales)).toEqual([])
  })
})

describe('the chart in words', () => {
  it('names each month over its first column, and shades the period before', () => {
    expect(resultGroups(resultColumns(FOUR_CYCLES))).toEqual([
      { from: 0, to: 2, name: 'Outubro', short: 'Out', previous: true, shaded: true },
      { from: 2, to: 4, name: 'Novembro', short: 'Nov', previous: false, shaded: false },
    ])
  })

  it('shades every other month when there is no period before', () => {
    expect(resultGroups(resultColumns(THREE_MONTHS)).map(({ shaded }) => shaded)).toEqual([true, false, true])
  })

  it('says that a month has no CMV %, too', () => {
    const months = [{ ...THREE_MONTHS.months[0]!, cmv_percent: null }, THREE_MONTHS.months[1]!]

    expect(resultColumns({ ...THREE_MONTHS, chart_by: 'month', cycles: [], months }).map(({ gap }) => gap)).toEqual(['Vendas incompletas', null])
  })

  it('names the last cycle and the one before it', () => {
    const results = { ...FOUR_CYCLES, cycles: [{ ...BEFORE_LAST, previous: true }, LAST] }

    expect(resultGroups(resultColumns(results), 'last_cycle').map(({ name }) => name)).toEqual(['Ciclo anterior', 'Último ciclo'])
  })

  it('sums the chart up from the first to the last value', () => {
    expect(resultSummary(FOUR_CYCLES)).toBe('CMV % de 30,5% em 12/10 a 32,2% em 03/12.')
    expect(resultSummary({ ...FOUR_CYCLES, cycles: [LAST] })).toBe('CMV % de 32,2% em 03/12.')
    expect(resultSummary(NOVEMBER_CMV_WITHOUT_SALES.results!)).toBe('CMV de R$ 50 em 26/10 a R$ 27.200 em 03/12.')
  })
})

describe('cmvOfRevenue', () => {
  it('is the CMV % of the whole period, or nothing when some of its sales are missing', () => {
    expect(cmvOfRevenue(NOVEMBER_CMV)).toBe('32.0')
    const { sales, results } = NOVEMBER_CMV
    // The total of the API still comes, with the cycles that have sales: here it would be a partial number
    expect(cmvOfRevenue({ ...NOVEMBER_CMV, sales: { ...sales!, status: 'incomplete', reasons: ['missing_days'] } })).toBeNull()
    // A cycle without revenue has its CMV in the card and is out of the percent
    expect(cmvOfRevenue({ ...NOVEMBER_CMV, results: { ...results!, total: { ...results!.total, cycles_with_revenue: 1 } } })).toBeNull()
    expect(cmvOfRevenue(NOVEMBER_CMV_WITHOUT_SALES)).toBeNull()
    expect(cmvOfRevenue({ ...NOVEMBER_CMV, results: null })).toBeNull()
    // Counted more than there was: a negative share of the revenue says nothing
    expect(cmvOfRevenue({ ...NOVEMBER_CMV, results: { ...results!, total: { ...results!.total, cmv_percent: '-6.0' } } })).toBeNull()
  })
})

describe('resultNotes', () => {
  const SALES = NOVEMBER_CMV.sales!

  it('says how many cycles have sales, and when the forecast may be low', () => {
    // case 11
    const partial = { ...FOUR_CYCLES, total: { ...FOUR_CYCLES.total, cycles_with_revenue: 1 } }
    const low = 'O gasto acima do previsto pode estar maior que o real: há produtos ignorados ou pratos sem custo completo nas vendas.'

    expect(resultNotes(FOUR_CYCLES, SALES)).toEqual([])
    expect(resultNotes(partial, SALES)).toEqual(['CMV % com as vendas de 1 de 2 ciclos.'])
    expect(resultNotes(FOUR_CYCLES, { ...SALES, ignored_products: 2 })).toEqual([low])
    expect(resultNotes(FOUR_CYCLES, { ...SALES, missing_cost_products: 1 })).toEqual([low])
    expect(resultNotes(NOVEMBER_CMV_WITHOUT_SALES.results!, { ...SALES, ignored_products: 2 })).toEqual([])
  })
})
