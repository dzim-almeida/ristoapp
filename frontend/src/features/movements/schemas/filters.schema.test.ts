import { describe, expect, it } from 'vitest'

import { readMovementsQuery, toMovementsQuery } from './filters.schema'

describe('movements filters in the URL', () => {
  it('reads the filters and falls back to the defaults', () => {
    // Transactions 05 · case 04
    expect(readMovementsQuery({ tipo: 'perda', periodo: 'personalizado', de: '2026-10-01', ate: '2026-10-13', pagina: '2' })).toEqual({
      search: '',
      type: 'perda',
      categoryId: null,
      period: 'personalizado',
      from: '2026-10-01',
      to: '2026-10-13',
      page: 2,
    })
    expect(readMovementsQuery({ tipo: 'xpto', pagina: '0' })).toMatchObject({ type: null, page: 1, period: 'hoje' })
    expect(readMovementsQuery({ periodo: 'personalizado' })).toMatchObject({ period: 'hoje', from: null, to: null })
    expect(readMovementsQuery({ periodo: 'personalizado', de: '2026-10-13', ate: '2026-10-01' }).period).toBe('hoje')
  })

  it('writes only what differs from the defaults', () => {
    expect(
      toMovementsQuery({ search: '', type: null, categoryId: null, period: 'hoje', from: null, to: null, page: 1 }),
    ).toEqual({})
    expect(
      toMovementsQuery({
        search: 'file',
        type: 'entrada',
        categoryId: null,
        period: 'personalizado',
        from: '2026-10-01',
        to: '2026-10-13',
        page: 3,
      }),
    ).toEqual({ busca: 'file', tipo: 'entrada', periodo: 'personalizado', de: '2026-10-01', ate: '2026-10-13', pagina: '3' })
  })
})
