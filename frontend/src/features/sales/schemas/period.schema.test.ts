import { describe, expect, it } from 'vitest'

import { periodError } from './period.schema'

const TODAY = '2026-11-18'

describe('period rules of the form', () => {
  it('refuses what the backend refuses, with its messages', () => {
    // Sales 11 · case 10
    expect(periodError({ start: '2026-11-10', end: '2026-11-09' }, TODAY)).toBe('O fim do período deve ser depois do início.')
    expect(periodError({ start: '2026-11-10', end: '2026-11-20' }, TODAY)).toBe('O fim do período não pode passar de amanhã.')
    expect(periodError({ start: '2026-11-20', end: '2026-11-20' }, TODAY)).toBe('O início do período não pode passar de amanhã.')
    expect(periodError({ start: '2026-08-18', end: '2026-11-18' }, TODAY)).toBe('O período pode ter no máximo 92 dias.')
  })

  it('accepts 92 days, one day and tomorrow', () => {
    // Sales 11 · case 10
    expect(periodError({ start: '2026-08-19', end: '2026-11-18' }, TODAY)).toBeNull()
    expect(periodError({ start: '2026-11-18', end: '2026-11-18' }, TODAY)).toBeNull()
    expect(periodError({ start: '2026-11-19', end: '2026-11-19' }, TODAY)).toBeNull()
  })
})
