import { describe, expect, it } from 'vitest'

import { CMV_ESTIMATED, CMV_EXACT, CMV_NONE, CMV_PRORATED } from '../fixtures'
import { parseCmvQuery } from './cmv-filters.schema'
import { cmvPeriodSchema } from './cmv.schema'

describe('cmvPeriodSchema', () => {
  it('accepts the exact, the prorated, the estimated and a period without CMV', () => {
    // Stock-Count 24 · case 3
    for (const period of [CMV_EXACT, CMV_PRORATED, CMV_ESTIMATED, CMV_NONE]) expect(cmvPeriodSchema.parse(period)).toEqual(period)
    expect(cmvPeriodSchema.safeParse({ ...CMV_EXACT, seal: 'rough' }).success).toBe(false)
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
})
