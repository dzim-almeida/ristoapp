import { describe, expect, it } from 'vitest'

import type { OrdersFilters } from '../types'
import { readOrdersQuery, toOrdersQuery } from './filters.schema'

const DEFAULTS: OrdersFilters = {
  search: '',
  status: null,
  categoryId: null,
  period: 'todos',
  from: null,
  to: null,
  page: 1,
}
const CATEGORY = '6f1c2a3b-4d5e-4f60-8a71-b2c3d4e5f601'

describe('readOrdersQuery', () => {
  it('falls back to the defaults field by field', () => {
    // Production 04 · case 02
    expect(
      readOrdersQuery({ status: 'x', pagina: '0', categoria: 'massas', periodo: 'ano', de: '01/10/2026' }),
    ).toEqual(DEFAULTS)
  })

  it('reads the URL values and writes them back without the defaults', () => {
    const filters = readOrdersQuery({
      busca: ' molho ',
      status: 'concluidas',
      categoria: CATEGORY,
      periodo: '7-dias',
      pagina: '2',
    })

    expect(filters).toEqual({ ...DEFAULTS, search: 'molho', status: 'completed', categoryId: CATEGORY, period: '7-dias', page: 2 })
    expect(toOrdersQuery(filters)).toEqual({
      busca: 'molho',
      status: 'concluidas',
      categoria: CATEGORY,
      periodo: '7-dias',
      pagina: '2',
    })
    expect(toOrdersQuery(DEFAULTS)).toEqual({})
  })

  it('keeps a custom period only with both days in order', () => {
    const custom = readOrdersQuery({ periodo: 'personalizado', de: '2026-10-01', ate: '2026-10-15' })

    expect(custom).toMatchObject({ period: 'personalizado', from: '2026-10-01', to: '2026-10-15' })
    expect(toOrdersQuery(custom)).toEqual({ periodo: 'personalizado', de: '2026-10-01', ate: '2026-10-15' })
    expect(readOrdersQuery({ periodo: 'personalizado', de: '2026-10-15', ate: '2026-10-01' })).toEqual(DEFAULTS)
    expect(readOrdersQuery({ periodo: 'personalizado', de: '2026-10-01' })).toEqual(DEFAULTS)
  })
})
