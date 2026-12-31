import { describe, expect, it } from 'vitest'

import { operationalToday } from '../utils'
import { periodError } from './period.schema'

const TODAY = '2026-11-18'

describe('period rules of the form', () => {
  it('refuses what the backend refuses, with its messages', () => {
    // Sales 11 · case 10; Sales 37 · case 04: the latest end is today (decision 250)
    expect(periodError({ start: '2026-11-10', end: '2026-11-09' }, TODAY)).toBe('O fim do período deve ser depois do início.')
    expect(periodError({ start: '2026-11-10', end: '2026-11-19' }, TODAY)).toBe('O fim do período não pode passar de hoje.')
    expect(periodError({ start: '2026-11-19', end: '2026-11-19' }, TODAY)).toBe('O início do período não pode passar de hoje.')
    expect(periodError({ start: '2026-08-18', end: '2026-11-18' }, TODAY)).toBe('O período pode ter no máximo 92 dias.')
  })

  it('accepts 92 days, one day and today', () => {
    // Sales 11 · case 10
    expect(periodError({ start: '2026-08-19', end: '2026-11-18' }, TODAY)).toBeNull()
    expect(periodError({ start: '2026-11-18', end: '2026-11-18' }, TODAY)).toBeNull()
  })

  it('turns the day at 4 a.m. in São Paulo', () => {
    // Sales 37 · case 04: 3 a.m. is still the 18th, 5 a.m. already the 19th
    const at3 = operationalToday(new Date('2026-11-19T06:00:00Z'))
    const at5 = operationalToday(new Date('2026-11-19T08:00:00Z'))

    expect([at3, at5]).toEqual(['2026-11-18', '2026-11-19'])
    expect(periodError({ start: '2026-11-19', end: '2026-11-19' }, at3)).not.toBeNull()
    expect(periodError({ start: '2026-11-19', end: '2026-11-19' }, at5)).toBeNull()
  })
})
