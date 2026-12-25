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
    // Transactions 22 · case 03
    expect(readMovementsQuery({ origem: 'compras' }).origin).toBe('purchasing')
    expect(toMovementsQuery(readMovementsQuery({ origem: 'compras' }))).toEqual({ origem: 'compras' })
    expect(toMovementsQuery(filters)).toEqual({ tipo: 'entrada-producao', origem: 'producao' })
  })

  it('maps each type filter to the API (§6.2)', () => {
    expect(TYPE_FILTERS['consumo-contagem']).toEqual({ type: 'count_consumption', itemKind: 'raw' })
    expect(TYPE_FILTERS['saida-sem-leitura']).toEqual({ type: 'count_consumption', itemKind: 'semi_prepared' })
    expect(TYPE_FILTERS['consumo-producao']).toEqual({ type: 'production_use', origin: 'production' })
    expect(TYPE_FILTERS.descarte).toEqual({ type: 'waste' })
  })

  it('reads "troca-unidade" and asks the changes of unit', () => {
    // Inventory 64 · case 18
    const filters = readMovementsQuery({ tipo: 'troca-unidade' })
    expect(TYPE_FILTERS[filters.type!]).toEqual({ type: 'unit_change' })
    expect(toMovementsQuery(filters)).toEqual({ tipo: 'troca-unidade' })
  })

  it('reads "ajuste-custo" and asks the cost adjustments', () => {
    // Transactions 24 · case 3
    const filters = readMovementsQuery({ tipo: 'ajuste-custo' })

    expect(filters.type).toBe('ajuste-custo')
    expect(TYPE_FILTERS[filters.type!]).toEqual({ type: 'cost_adjustment' })
    expect(toListParams({ ...BASE, type: 'cost_adjustment' })).toMatchObject({ movement_type: 'cost_adjustment' })
    expect(toMovementsQuery(filters)).toEqual({ tipo: 'ajuste-custo' })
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
