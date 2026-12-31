// Tests of utils/cmv.ts.
import { describe, expect, it } from 'vitest'

import { cycleSchema, type Cycle, type CycleComposition } from '@/features/stock-count/schemas/cmv.schema'
import { ADJUSTED_CYCLE, CYCLE_CT0041, CYCLES } from '@/features/stock-count/test-support/fixtures'
import { addDecimal } from '@/shared/utils/decimal'

import {
  CYCLE_PARTIAL_NOTE,
  cmvComposition,
  absoluteMoney,
  hasCostAdjustment,
  lowersStock,
  cmvDayLabel,
  cmvDaySeal,
  cmvShare,
  cycleNoticeText,
  cycleRevisionNotice,
  cycleSpan,
  cycleStamp,
  lastRevision,
  operationalDay,
  periodLabel,
  periodOf,
  ringArcPath,
  shiftPeriod,
  shortDate,
  stockRing,
} from './cmv'

const withComposition = (total: string, composition: Partial<CycleComposition>): Cycle => ({ ...CYCLE_CT0041, total, composition: { ...CYCLE_CT0041.composition, ...composition } })

/** What the legend adds up to: the lines above the divider minus the ones below it. */
const legendSum = (cycle: Cycle) =>
  cmvComposition(cycle).legend.reduce((sum, line) => (line.value === null ? sum : addDecimal(sum, line.reduces ? `-${line.value}` : line.value, 2)), '0.00')

describe('the rings of the "CMV do ciclo" card (Stock-Count 34)', () => {
  it('closes the legend of the composition on the CMV total, with what lowers it below the divider', () => {
    // Stock-Count 34 · case 17
    const cases = [
      CYCLE_CT0041,
      withComposition('760.70', { surpluses: '10.00', others: '-5.00' }),
      withComposition('753.70', { adjustments: '-10.00' }),
    ]
    for (const cycle of cases) expect(legendSum(cycle)).toBe(cycle.total)
    const { legend, arcs } = cmvComposition(cases[1]!)
    expect(legend.filter((line) => line.reduces).map((line) => [line.key, line.value])).toEqual([['surpluses', '10.00'], ['others', '5.00']])
    expect(arcs.map((arc) => arc.key)).toEqual(['unexplained', 'production', 'adjustments', 'losses'])
    expect(arcs[0]!.from).toBe(0)
    expect(arcs[arcs.length - 1]!.to).toBe(1)
  })

  it('keeps a zero part in the legend without a slice, shows "Outros" only with a value, and draws no arc without a positive part', () => {
    // Stock-Count 34 §12.3
    const zero = cmvComposition(withComposition('0.00', { unexplained: '0.00', production: '0.00', adjustments: '0.00', losses: '0.00' }))
    expect(zero.legend.map((line) => line.key)).toEqual(['unexplained', 'production', 'adjustments', 'losses', 'sales'])
    expect(zero.arcs).toEqual([])
    expect(cmvComposition(withComposition('780.70', { others: '5.00' })).arcs.map((arc) => arc.key)).toContain('others')
  })

  it('splits the stock of the cycle in CMV and what stayed, with the purchases at the end of the ring', () => {
    // Stock-Count 34 · case 18
    const ring = stockRing(CYCLE_CT0041)
    expect(ring.drawable).toBe(true)
    expect(ring.arcs.map((arc) => arc.key)).toEqual(['cmv', 'stock'])
    expect(ring.arcs[0]!.to).toBeCloseTo(0.7698, 4)
    expect(ring.arcs[1]!.from).toBeCloseTo(0.7698, 4)
    expect(ring.arcs[1]!.to).toBe(1)
    expect(ring.purchases!.from).toBeCloseTo(0.9206, 4)
    expect(ring.purchases!.to).toBe(1)
    expect(ring.purchases!.under).toBeCloseTo(0.7698, 4)
    expect(ring.legend.map((line) => line.value)).toEqual(['775.70', '232.00', '80.00', '927.70'])
    expect(stockRing({ ...CYCLE_CT0041, entries_value: '0.00' }).purchases).toBeNull()
    for (const cycle of [
      { ...CYCLE_CT0041, stock_value: '0.00', stock_cmv_percent: null },
      { ...CYCLE_CT0041, total: '-30.00', stock_cmv_percent: '-3.0' },
    ]) {
      expect(stockRing(cycle)).toMatchObject({ drawable: false, arcs: [], purchases: null })
      expect(stockRing(cycle).legend).toHaveLength(4)
    }
  })

  it('Stock-Count 43 case 2: adds "Ajuste de custo" to the stock legend only with an adjustment', () => {
    const ring = stockRing(ADJUSTED_CYCLE)
    expect(ring.legend.at(-1)).toMatchObject({ key: 'adjustment', label: 'Ajuste de custo', value: '-510.00', tone: 'muted', absolute: true })
    expect(ring.legend.map((line) => line.key)).toEqual(['cmv', 'stock', 'purchases', 'opening', 'adjustment'])
    expect(stockRing(CYCLE_CT0041).legend.map((line) => line.key)).not.toContain('adjustment')
    // The purchases stay the last part of the stock of the cycle
    expect(stockRing({ ...ADJUSTED_CYCLE, entries_value: '355.00' }).purchases!.from).toBeCloseTo(0.9, 4)
  })

  it('writes the adjustment without its sign and tells when it lowers the stock', () => {
    expect(absoluteMoney('-510.00')).toBe('R$ 510,00')
    expect(absoluteMoney('55.00')).toBe('R$ 55,00')
    expect(lowersStock(ADJUSTED_CYCLE)).toBe(true)
    expect(lowersStock({ cost_adjustments_value: '55.00' })).toBe(false)
    expect(hasCostAdjustment(ADJUSTED_CYCLE)).toBe(true)
    expect(hasCostAdjustment(CYCLE_CT0041)).toBe(false)
  })

  it('draws the arc the long way round only past half a turn', () => {
    // Stock-Count 34 · case 19
    expect(ringArcPath(0, 0.5)).toBe('M 92 0 A 92 92 0 0 1 92 184 L 92 154 A 62 62 0 0 0 92 30 Z')
    expect(ringArcPath(0, 0.75)).toContain('A 92 92 0 1 1 0 92')
  })

  it('accepts a cycle with the composition and a null percent, and refuses one without the composition', () => {
    // Stock-Count 34 · case 20
    expect(cycleSchema.parse({ ...CYCLE_CT0041, stock_cmv_percent: null }).composition.unexplained).toBe('678.70')
    const { composition: _, ...without } = CYCLE_CT0041
    expect(cycleSchema.safeParse(without).success).toBe(false)
  })
})

describe('the period CMV', () => {
  it('turns the operational day at 4 a.m. in São Paulo', () => {
    // Stock-Count 24 · case 1 (São Paulo is UTC−3)
    expect(operationalDay(new Date('2026-11-25T06:59:00Z'))).toBe('2026-11-24')
    expect(operationalDay(new Date('2026-11-25T07:00:00Z'))).toBe('2026-11-25')
  })

  it('finds the week, the fortnight and the month, and the period before and after', () => {
    // Stock-Count 24 · case 2
    expect(periodOf('dia', '2026-11-25')).toEqual({ start: '2026-11-25', end: '2026-11-25' })
    expect(periodOf('semana', '2026-11-25')).toEqual({ start: '2026-11-23', end: '2026-11-29' })
    expect(periodOf('semana', '2026-11-29')).toEqual({ start: '2026-11-23', end: '2026-11-29' })
    expect(periodOf('quinzena', '2026-11-15')).toEqual({ start: '2026-11-01', end: '2026-11-15' })
    expect(periodOf('quinzena', '2026-02-16')).toEqual({ start: '2026-02-16', end: '2026-02-28' })
    expect(periodOf('mes', '2026-12-04')).toEqual({ start: '2026-12-01', end: '2026-12-31' })
    expect(shiftPeriod('semana', { start: '2026-11-23', end: '2026-11-29' }, -1)).toEqual({ start: '2026-11-16', end: '2026-11-22' })
    expect(shiftPeriod('quinzena', { start: '2026-11-16', end: '2026-11-30' }, 1)).toEqual({ start: '2026-12-01', end: '2026-12-15' })
    expect(shiftPeriod('mes', { start: '2026-01-01', end: '2026-01-31' }, -1)).toEqual({ start: '2025-12-01', end: '2025-12-31' })
    expect(periodLabel('semana', { start: '2026-11-23', end: '2026-11-29' })).toBe('23/11 a 29/11/2026')
    expect(periodLabel('dia', { start: '2026-11-25', end: '2026-11-25' })).toBe('25/11/2026')
    expect(periodLabel('mes', { start: '2026-11-01', end: '2026-11-30' })).toBe('Novembro de 2026')
    expect(periodLabel('livre', { start: '2025-12-29', end: '2026-01-04' })).toBe('29/12/2025 a 04/01/2026')
    expect(cmvDayLabel('2026-11-23')).toBe('Seg 23')
  })

  it('seals each day by what it holds', () => {
    // Stock-Count 24 · case 8
    expect(cmvDaySeal({ status: 'exact', value: '58.54', known: '0.00' })).toBe('Rateado')
    expect(cmvDaySeal({ status: 'exact', value: '119.81', known: '32.00' })).toBe('Parte conhecida')
    expect(cmvDaySeal({ status: 'exact', value: '32.00', known: '32.00' })).toBeNull()
    expect(cmvDaySeal({ status: 'estimated', value: '60.00', known: '10.00' })).toBe('Estimado')
    expect(cmvDaySeal({ status: 'none', value: null, known: null })).toBeNull()
  })
})

describe('cycleNoticeText (Stock-Count 32 §10.1)', () => {
  it('tells how many days ago the last complete count was, when this week has no closing', () => {
    // Stock-Count 32 §16 · case 07b: 8 days ago
    expect(cycleNoticeText('2026-11-29T22:48:00Z', '2026-12-07')).toEqual({
      title: 'O ciclo da semana ainda não fechou: a última contagem completa foi há 8 dias.',
      text: 'Uma contagem completa de todos os insumos fecha o ciclo. O CMV fechado só aparece no relatório depois disso.',
    })
    expect(cycleNoticeText('2026-12-06T12:00:00Z', '2026-12-07')!.title).toContain('foi há 1 dia.')
  })

  it('shows nothing when the count of this week closed the cycle, or when there is no complete count', () => {
    // 2026-12-07 is a Monday: the week starts today
    expect(cycleNoticeText('2026-12-07T10:00:00Z', '2026-12-09')).toBeNull()
    expect(cycleNoticeText('2026-12-06T12:00:00Z', '2026-12-07')).not.toBeNull()
    expect(cycleNoticeText(null, '2026-12-07')).toBeNull()
  })
})

describe('the CMV by closed cycle (Stock-Count 32 §10.5, Revisão 6)', () => {
  it('writes the span of a cycle with the cuts of its two closings, in São Paulo', () => {
    // Stock-Count 32 · case 09
    expect(cycleStamp('2026-11-23T01:40:00Z')).toBe('22/11 22:40')
    expect(cycleSpan(CYCLES[2]!)).toBe('22/11 22:40 a 29/11 22:48')
    expect(shortDate('2026-12-06T13:00:00Z')).toBe('06/12')
  })

  it('says why a cycle was revised, with the item and the reason, and "Era" only when the API gives the difference', () => {
    // Stock-Count 32 · case 09 (Q2A)
    const reversed = CYCLES[2]!
    expect(lastRevision(CYCLES[0]!)).toBeNull()
    expect(cycleRevisionNotice(CYCLES[0]!)).toBeNull()
    // G06n: "O ciclo de {dates} foi revisado em {date}." and the reason on the second line, without the time or the count code
    expect(cycleRevisionNotice(reversed)).toEqual({
      title: 'O ciclo de 22/11 a 29/11 foi revisado em 06/12.',
      text: 'Foi corrigido por estorno de Filé mignon: Leitura lançada por engano.',
    })
    const base = { at: '2026-12-06T13:00:00Z', reason: null, item: null, movement_type: null, value: null }
    expect(cycleRevisionNotice({ ...reversed, revisions: [{ ...base, kind: 'closing_reversed' }] })!.text).toBe('Teve o fechamento estornado.')
    const changed = cycleRevisionNotice({ ...reversed, total: '761.20', revisions: [{ ...base, kind: 'changed_since_validation', item: { id: reversed.start.execution.id, name: 'Tomate italiano' }, value: '-2.50' }] })!
    expect(changed.text).toBe('Mudou desde a validação (Tomate italiano). Era R$ 763,70 na validação.')
  })

  it('tells the share of an item in the CMV of the cycle, kept between 0 and 100, and 0 without a CMV', () => {
    expect(cmvShare('540.00', '775.70')).toBeCloseTo(69.6, 1)
    expect(cmvShare('10', '0')).toBe(0)
    expect(cmvShare('-5', '775.70')).toBe(0)
    expect(cmvShare('900', '775.70')).toBe(100)
    expect(CYCLE_PARTIAL_NOTE).toContain('Este ciclo teve contagem parcial.')
  })
})

describe('the sales in the composition (Stock-Count 61 · case 04)', () => {
  const line = (cycle: Cycle, key: string) => cmvComposition(cycle).legend.find((entry) => entry.key === key)

  it('gives the sales their value and their slice, and keeps a negative unexplained below the divider', () => {
    const sold = withComposition('775.70', { unexplained: '-20.00', sales: '700.50' })
    expect(line(sold, 'sales')).toEqual({ key: 'sales', label: 'Vendas', value: '700.50', tone: 'sales', reduces: false })
    expect(cmvComposition(sold).arcs.map((arc) => arc.key)).toEqual(['sales', 'production', 'adjustments', 'losses'])
    expect(line(sold, 'unexplained')).toEqual({ key: 'unexplained', label: 'Não explicado', value: '20.00', tone: 'unexplained', reduces: true })
    expect(legendSum(sold)).toBe('777.50')
  })

  it('keeps "–" and no slice without comparison, and no slice for a zero', () => {
    expect(line(CYCLE_CT0041, 'sales')!.value).toBeNull()
    expect(cmvComposition(CYCLE_CT0041).arcs.map((arc) => arc.key)).not.toContain('sales')
    const zero = withComposition('775.70', { sales: '0.00' })
    expect(line(zero, 'sales')!.value).toBe('0.00')
    expect(cmvComposition(zero).arcs.map((arc) => arc.key)).not.toContain('sales')
  })
})
