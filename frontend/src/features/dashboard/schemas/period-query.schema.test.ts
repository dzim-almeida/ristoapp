import { describe, expect, it } from 'vitest'

import type { PeriodChoice } from '../types'
import { readPeriodQuery, toPeriodParams, toPeriodQuery } from './period-query.schema'

const FIRST = '00000000-0000-4000-8000-000000000001'
const LAST = '00000000-0000-4000-8000-000000000002'

describe('the period in the address', () => {
  // Dashboard 07 · case 03
  it.each<[string, Record<string, string>, PeriodChoice | null, Record<string, string | number>]>([
    ['nothing', {}, null, {}],
    ['last cycle', { periodo: 'ultimo-ciclo' }, { period: 'last_cycle' }, { period: 'last_cycle' }],
    ['last 3 cycles', { periodo: 'ultimos-3-ciclos' }, { period: 'last_3_cycles' }, { period: 'last_3_cycles' }],
    [
      'custom',
      { periodo: 'personalizado', de: FIRST, ate: LAST },
      { period: 'custom', firstCountId: FIRST, lastCountId: LAST },
      { period: 'custom', first_count_id: FIRST, last_count_id: LAST },
    ],
    ['month', { periodo: 'mes', mes: '2026-11' }, { period: 'month', month: '2026-11' }, { period: 'month', month: '2026-11' }],
    ['last 3 months', { periodo: 'ultimos-3-meses' }, { period: 'last_3_months' }, { period: 'last_3_months' }],
    ['year', { periodo: 'ano', ano: '2026' }, { period: 'year', year: 2026 }, { period: 'year', year: 2026 }],
    ['open', { periodo: 'em-aberto' }, { period: 'open' }, { period: 'open' }],
  ])('%s goes to the API and back to the URL', (_, query, choice, params) => {
    expect(readPeriodQuery(query)).toEqual(choice)
    expect(toPeriodParams(choice)).toEqual(params)
    expect(toPeriodQuery(choice)).toEqual(query)
  })

  // case 04
  it.each([
    [{ periodo: 'mes', mes: '2026-13' }],
    [{ periodo: 'mes' }],
    [{ periodo: 'personalizado', de: FIRST }],
    [{ periodo: 'personalizado', de: FIRST, ate: '12' }],
    [{ periodo: 'ano', ano: '26' }],
    [{ periodo: 'ano', ano: '1999' }],
    [{ periodo: 'semana' }],
    [{ mes: '2026-11' }],
  ])('%o is the default period', (query) => {
    expect(readPeriodQuery(query)).toBeNull()
  })

  it('reads the first value of a repeated parameter', () => {
    expect(readPeriodQuery({ periodo: ['ano', 'mes'], ano: '2026' })).toEqual({ period: 'year', year: 2026 })
  })
})
