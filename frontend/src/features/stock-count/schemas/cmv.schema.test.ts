import { describe, expect, it } from 'vitest'

import { CMV_CYCLES, CMV_EMPTY, CYCLE_DETAIL, CYCLES } from '../fixtures'
import { parseCmvQuery } from './cmv-filters.schema'
import { cmvCyclesSchema, cycleDetailSchema, cycleRevisionSchema } from './cmv.schema'

describe('cmvCyclesSchema', () => {
  it('accepts the closed cycles, the incomplete ones and a period without a cycle (the shape of GET /stock-count/cmv)', () => {
    // Stock-Count 32 · case 09 to 11
    for (const period of [CMV_CYCLES, CMV_EMPTY]) expect(cmvCyclesSchema.parse(period)).toEqual(period)
    expect(cmvCyclesSchema.safeParse({ ...CMV_CYCLES, cycles: [{ ...CYCLES[0]!, total: 'abc' }] }).success).toBe(false)
    // The old shape of the period (seal and days) is no longer the contract
    expect(cmvCyclesSchema.safeParse({ start: '2026-11-23', end: '2026-11-29', seal: 'exact', total: '763.70', days: [] }).success).toBe(false)
  })

  it('knows the three kinds of revision and refuses another one', () => {
    // Stock-Count 32 · case 09
    const base = { at: '2026-12-06T13:00:00Z', reason: null, item: null, movement_type: null, value: null }
    for (const kind of ['reversal', 'closing_reversed', 'changed_since_validation']) expect(cycleRevisionSchema.safeParse({ ...base, kind }).success).toBe(true)
    expect(cycleRevisionSchema.safeParse({ ...base, kind: 'other' }).success).toBe(false)
  })
})

describe('cycleDetailSchema', () => {
  it('accepts the cycle with its items, one of them with a surplus', () => {
    // Stock-Count 32 · case 12
    expect(cycleDetailSchema.parse(CYCLE_DETAIL)).toEqual(CYCLE_DETAIL)
    expect(CYCLE_DETAIL.items.some((item) => item.negative)).toBe(true)
  })
})

describe('parseCmvQuery', () => {
  const TODAY = '2026-12-04'
  it('reads the mode and the dates, and falls back to the current week', () => {
    // Stock-Count 24 · case 4
    const week = { mode: 'semana', start: '2026-11-30', end: '2026-12-06' }
    expect(parseCmvQuery({}, TODAY)).toEqual(week)
    expect(parseCmvQuery({ modo: 'ano', de: '2026-11-02' }, TODAY)).toEqual(week)
    expect(parseCmvQuery({ modo: 'mes', de: '2026-11-17' }, TODAY)).toEqual({ mode: 'mes', start: '2026-11-01', end: '2026-11-30' })
    // A day after today, or no day, takes today
    expect(parseCmvQuery({ modo: 'quinzena', de: '2027-01-02' }, TODAY)).toEqual({ mode: 'quinzena', start: '2026-12-01', end: '2026-12-15' })
    expect(parseCmvQuery({ modo: 'livre', de: '2026-11-03', ate: '2026-11-20' }, TODAY)).toEqual({ mode: 'livre', start: '2026-11-03', end: '2026-11-20' })
    expect(parseCmvQuery({ modo: 'livre', de: '2026-11-03', ate: '2026-12-05' }, TODAY)).toEqual(week)
    expect(parseCmvQuery({ modo: 'livre', de: '2025-11-01', ate: '2026-11-20' }, TODAY)).toEqual(week)
    expect(parseCmvQuery({ modo: 'livre', de: '2026-11-20', ate: '2026-11-03' }, TODAY)).toEqual(week)
  })

  it('has no day mode: a cycle never lasts a day (Stock-Count 32 §10.5, G03a)', () => {
    // Stock-Count 32 · Revisão 6
    expect(parseCmvQuery({ modo: 'dia', de: '2026-12-02' }, TODAY)).toEqual({ mode: 'semana', start: '2026-11-30', end: '2026-12-06' })
  })
})
