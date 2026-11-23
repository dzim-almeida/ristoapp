import { describe, expect, it } from 'vitest'

import { TYPE_FILTERS } from '../constants'
import { toListParams } from '../service'
import { readMovementsQuery, toMovementsQuery } from './filters.schema'

describe('movements filters in the URL', () => {
  it('reads the filters and falls back to the defaults', () => {
    // Transactions 05 · case 04
    expect(readMovementsQuery({ tipo: 'perda', periodo: 'personalizado', de: '2026-10-01', ate: '2026-10-13', pagina: '2' })).toEqual({
      search: '',
      type: 'perda',
      origin: null,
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
      toMovementsQuery({ search: '', type: null, origin: null, categoryId: null, period: 'hoje', from: null, to: null, page: 1 }),
    ).toEqual({})
    expect(
      toMovementsQuery({
        search: 'file',
        type: 'entrada',
        origin: null,
        categoryId: null,
        period: 'personalizado',
        from: '2026-10-01',
        to: '2026-10-13',
        page: 3,
      }),
    ).toEqual({ busca: 'file', tipo: 'entrada', periodo: 'personalizado', de: '2026-10-01', ate: '2026-10-13', pagina: '3' })
  })

  it('reads and writes the production output type and the origin', () => {
    // Transactions 12 · case 02
    const filters = readMovementsQuery({ tipo: 'entrada-producao', origem: 'producao' })

    expect(filters).toMatchObject({ type: 'entrada-producao', origin: 'production' })
    expect(TYPE_FILTERS[filters.type!]).toBe('production_output')
    expect(readMovementsQuery({ origem: 'x' }).origin).toBeNull()
    expect(toMovementsQuery(filters)).toEqual({ tipo: 'entrada-producao', origem: 'producao' })
  })

  it('sends the origin to the API', () => {
    // Transactions 12 · case 03
    const period = { createdFrom: '2026-10-29T03:00:00.000Z', createdTo: '2026-10-30T03:00:00.000Z' }

    expect(toListParams({ search: '', type: null, origin: 'production', categoryId: null, period, page: 1 })).toMatchObject({
      origin: 'production',
    })
    expect(toListParams({ search: '', type: null, origin: null, categoryId: null, period, page: 1 })).not.toHaveProperty('origin')
  })

  it('reads and writes the sales origin and the sale consumption type', () => {
    // Transactions 17 · case 03
    const filters = readMovementsQuery({ origem: 'vendas', tipo: 'consumo-venda' })

    expect(filters).toMatchObject({ origin: 'sales', type: 'consumo-venda' })
    expect(toMovementsQuery(filters)).toEqual({ origem: 'vendas', tipo: 'consumo-venda' })
  })

  it('sends the sale consumption type and the sales origin to the API', () => {
    // Transactions 17 · case 04
    const period = { createdFrom: '2026-11-17T03:00:00.000Z', createdTo: '2026-11-18T03:00:00.000Z' }

    expect(
      toListParams({ search: '', type: 'sale_consumption', origin: 'sales', categoryId: null, period, page: 1 }),
    ).toMatchObject({ movement_type: 'sale_consumption', origin: 'sales' })
  })
})
