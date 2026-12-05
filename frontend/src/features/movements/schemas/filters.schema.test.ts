import { describe, expect, it } from 'vitest'

import { TYPE_FILTERS } from '../constants'
import { toListParams } from '../service'
import { readMovementsQuery, toMovementsQuery } from './filters.schema'

const PERIOD = { createdFrom: '2026-11-17T03:00:00.000Z', createdTo: '2026-11-18T03:00:00.000Z' }
const BASE = { search: '', type: null, itemKind: null, origin: null, categoryId: null, period: PERIOD, page: 1 }

describe('movements filters in the URL', () => {
  it('reads the filters and falls back to the defaults ("Este mês")', () => {
    // Transactions 05 · case 04; default period of Transactions 20
    expect(
      readMovementsQuery({ tipo: 'descarte', periodo: 'personalizado', de: '2026-10-01', ate: '2026-10-13', pagina: '2' }),
    ).toEqual({
      search: '',
      type: 'descarte',
      origin: null,
      categoryId: null,
      period: 'personalizado',
      from: '2026-10-01',
      to: '2026-10-13',
      page: 2,
    })
    expect(readMovementsQuery({ tipo: 'xpto', pagina: '0' })).toMatchObject({ type: null, page: 1, period: 'mes' })
    expect(readMovementsQuery({ periodo: 'personalizado' })).toMatchObject({ period: 'mes', from: null, to: null })
    expect(readMovementsQuery({ periodo: 'personalizado', de: '2026-10-13', ate: '2026-10-01' }).period).toBe('mes')
  })

  it('reads and writes the dashboard period, with instants that carry a time zone', () => {
    // Transactions 21 · case 1
    const filters = readMovementsQuery({ periodo: 'painel', de: '2026-11-23T07:00:00.000Z', ate: '2026-11-30T07:00:00.000Z' })

    expect(filters).toMatchObject({ period: 'painel', from: '2026-11-23T07:00:00.000Z', to: '2026-11-30T07:00:00.000Z' })
    expect(toMovementsQuery(filters)).toEqual({ periodo: 'painel', de: '2026-11-23T07:00:00.000Z', ate: '2026-11-30T07:00:00.000Z' })
    // Reversed, equal, without a time zone or without one of them: the default period
    expect(readMovementsQuery({ periodo: 'painel', de: '2026-11-30T07:00:00.000Z', ate: '2026-11-23T07:00:00.000Z' })).toMatchObject({ period: 'mes', from: null, to: null })
    expect(readMovementsQuery({ periodo: 'painel', de: '2026-11-23T07:00:00.000Z', ate: '2026-11-23T07:00:00.000Z' }).period).toBe('mes')
    expect(readMovementsQuery({ periodo: 'painel', de: '2026-11-23T04:00:00', ate: '2026-11-30T07:00:00.000Z' }).period).toBe('mes')
    expect(readMovementsQuery({ periodo: 'painel', de: '2026-11-23T07:00:00.000Z' }).period).toBe('mes')
    // A day is not an instant, and an instant is not a day of "Personalizado"
    expect(readMovementsQuery({ periodo: 'painel', de: '2026-11-23', ate: '2026-11-30' }).period).toBe('mes')
    expect(readMovementsQuery({ periodo: 'personalizado', de: '2026-11-23T07:00:00.000Z', ate: '2026-11-30T07:00:00.000Z' }).period).toBe('mes')
  })

  it('sends the old types of the URL to "Todos os tipos" (§6.2)', () => {
    for (const tipo of ['saida', 'perda', 'ajuste', 'consumo-venda', 'saldo-inicial']) {
      expect(readMovementsQuery({ tipo }).type).toBeNull()
    }
  })

  it('writes only what differs from the defaults', () => {
    expect(
      toMovementsQuery({ search: '', type: null, origin: null, categoryId: null, period: 'mes', from: null, to: null, page: 1 }),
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

  it('reads and writes the production output type and the origins', () => {
    // Transactions 12 · case 02; the count origin of Transactions 20
    const filters = readMovementsQuery({ tipo: 'entrada-producao', origem: 'producao' })

    expect(filters).toMatchObject({ type: 'entrada-producao', origin: 'production' })
    expect(TYPE_FILTERS[filters.type!]).toEqual({ type: 'production_output' })
    expect(readMovementsQuery({ origem: 'x' }).origin).toBeNull()
    expect(readMovementsQuery({ origem: 'contagem' }).origin).toBe('stock_count')
    expect(toMovementsQuery(filters)).toEqual({ tipo: 'entrada-producao', origem: 'producao' })
  })

  it('maps each type filter to the API (§6.2)', () => {
    expect(TYPE_FILTERS['consumo-contagem']).toEqual({ type: 'count_consumption', itemKind: 'raw' })
    expect(TYPE_FILTERS['saida-sem-leitura']).toEqual({ type: 'count_consumption', itemKind: 'semi_prepared' })
    expect(TYPE_FILTERS['consumo-producao']).toEqual({ type: 'production_use', origin: 'production' })
    expect(TYPE_FILTERS.descarte).toEqual({ type: 'waste' })
  })

  it('asks the reversals with the type only when told to', () => {
    // Transactions 21 · case 11
    expect(toListParams({ ...BASE, type: 'purchase', includeReversals: true })).toMatchObject({
      movement_type: 'purchase',
      include_reversals: true,
    })
    expect(toListParams({ ...BASE, type: 'purchase' })).not.toHaveProperty('include_reversals')
    expect(toListParams({ ...BASE, includeReversals: true })).not.toHaveProperty('include_reversals')
  })

  it('sends the type, the kind and the origin to the API', () => {
    // Transactions 12 · case 03 and Transactions 20 · case 06
    expect(toListParams({ ...BASE, origin: 'production' })).toMatchObject({ origin: 'production' })
    expect(toListParams(BASE)).not.toHaveProperty('origin')
    expect(toListParams(BASE)).not.toHaveProperty('item_kind')
    expect(toListParams({ ...BASE, type: 'count_consumption', itemKind: 'semi_prepared' })).toMatchObject({
      movement_type: 'count_consumption',
      item_kind: 'semi_prepared',
    })
  })
})
