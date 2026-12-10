// Tests of utils/cmv.ts.
import { describe, expect, it } from 'vitest'

import { CYCLES } from '@/features/stock-count/test-support/fixtures'

import {
  CYCLE_PARTIAL_NOTE,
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
  shiftPeriod,
  shortDate,
} from './cmv'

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
