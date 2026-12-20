import { describe, expect, it } from 'vitest'

import { readPurchaseQuery, toPurchaseParams, toPurchaseQuery } from './purchase-filters.schema'

const NO_PERIOD = { preset: 'todo', start: null, end: null } as const

describe('purchase filters in the URL (Purchasing 05 §7.2)', () => {
  it('reads an empty query as the Compras tab, all situations, no search, page 1', () => {
    // case 1
    expect(readPurchaseQuery({})).toEqual({ tab: 'purchases', status: 'all', search: '', page: 1, period: NO_PERIOD, supplierId: null })
  })

  it('reads the tab and the situation; anything else is the default', () => {
    // case 2
    expect(readPurchaseQuery({ aba: 'rascunhos' }).tab).toBe('drafts')
    expect(readPurchaseQuery({ aba: 'outra' }).tab).toBe('purchases')
    expect(readPurchaseQuery({ situacao: 'concluidas' }).status).toBe('completed')
    expect(readPurchaseQuery({ situacao: 'feitas' }).status).toBe('placed')
    expect(readPurchaseQuery({ situacao: 'canceladas' }).status).toBe('cancelled')
    expect(readPurchaseQuery({ situacao: 'x' }).status).toBe('all')
    expect(readPurchaseQuery({ aba: 'rascunhos', situacao: 'feitas' }).status).toBe('all') // only the Compras tab filters
  })

  it('reads a bad page as 1, cuts a long search and takes the first of a repeated parameter', () => {
    // case 3
    expect(readPurchaseQuery({ pagina: '0' }).page).toBe(1)
    expect(readPurchaseQuery({ pagina: 'x' }).page).toBe(1)
    expect(readPurchaseQuery({ busca: 'a'.repeat(130) }).search).toHaveLength(120)
    expect(readPurchaseQuery({ busca: ['CP-0042', 'outra'], pagina: ['2', '3'] })).toMatchObject({ search: 'CP-0042', page: 2 })
  })

  it('writes the query without the empty ones', () => {
    // case 4
    expect(toPurchaseQuery({ tab: 'purchases', status: 'all', search: '', page: 1, period: NO_PERIOD, supplierId: null })).toEqual({})
    expect(toPurchaseQuery({ tab: 'drafts', status: 'all', search: 'pão', page: 3, period: NO_PERIOD, supplierId: null })).toEqual({ aba: 'rascunhos', busca: 'pão', pagina: '3' })
    expect(toPurchaseQuery({ tab: 'purchases', status: 'completed', search: '', page: 1, period: NO_PERIOD, supplierId: null })).toEqual({ situacao: 'concluidas' })
  })

  it('builds the API params: draft tab asks status=draft, Compras sends the status only when set', () => {
    // case 5
    expect(toPurchaseParams({ tab: 'drafts', status: 'placed', search: '', page: 1, period: NO_PERIOD, supplierId: null })).toEqual({ page: 1, page_size: 20, status: 'draft' })
    expect(toPurchaseParams({ tab: 'purchases', status: 'all', search: '', page: 2, period: NO_PERIOD, supplierId: null })).toEqual({ page: 2, page_size: 20 })
    expect(toPurchaseParams({ tab: 'purchases', status: 'placed', search: '42', page: 1, period: NO_PERIOD, supplierId: null })).toEqual({ page: 1, page_size: 20, status: 'placed', search: '42' })
  })
})

describe('period and supplier filters (Purchasing 18 §7.2)', () => {
  const SUPPLIER = '11111111-1111-4111-8111-111111111111'

  it('reads the preset of ?periodo; no word or an unknown one is the whole period', () => {
    // case 8
    expect(readPurchaseQuery({ periodo: 'hoje' }).period).toEqual({ preset: 'hoje', start: null, end: null })
    expect(readPurchaseQuery({ periodo: '7-dias' }).period).toEqual({ preset: '7-dias', start: null, end: null })
    expect(readPurchaseQuery({ periodo: 'mes' }).period).toEqual({ preset: 'mes', start: null, end: null })
    expect(readPurchaseQuery({ periodo: 'ontem' }).period).toEqual(NO_PERIOD)
    expect(readPurchaseQuery({}).period).toEqual(NO_PERIOD)
  })

  it('reads "personalizado" with both days; a bad day, one day or an end before the start is the whole period', () => {
    // case 9
    expect(readPurchaseQuery({ periodo: 'personalizado', de: '2026-12-01', ate: '2026-12-19' }).period).toEqual({
      preset: 'personalizado',
      start: '2026-12-01',
      end: '2026-12-19',
    })
    expect(readPurchaseQuery({ periodo: 'personalizado', de: '2026-12-19', ate: '2026-12-19' }).period.preset).toBe('personalizado')
    expect(readPurchaseQuery({ periodo: 'personalizado', de: '2026-13-01', ate: '2026-12-19' }).period).toEqual(NO_PERIOD)
    expect(readPurchaseQuery({ periodo: 'personalizado', de: '2026-12-01' }).period).toEqual(NO_PERIOD)
    expect(readPurchaseQuery({ periodo: 'personalizado' }).period).toEqual(NO_PERIOD)
    expect(readPurchaseQuery({ periodo: 'personalizado', de: '2026-12-19', ate: '2026-12-01' }).period).toEqual(NO_PERIOD)
  })

  it('takes the days only from "personalizado"', () => {
    // case 9b
    expect(readPurchaseQuery({ periodo: 'mes', de: '2026-12-01', ate: '2026-12-19' }).period).toEqual({ preset: 'mes', start: null, end: null })
    expect(readPurchaseQuery({ de: '2026-12-01', ate: '2026-12-19' }).period).toEqual(NO_PERIOD)
  })

  it('ignores a supplier that is not a UUID', () => {
    // case 10
    expect(readPurchaseQuery({ fornecedor: SUPPLIER }).supplierId).toBe(SUPPLIER)
    expect(readPurchaseQuery({ fornecedor: 'abc' }).supplierId).toBeNull()
  })

  it('writes ?periodo, with ?de and ?ate only for "personalizado", and only in the Compras tab', () => {
    // case 11
    const base = { tab: 'purchases', status: 'all', search: '', page: 1, supplierId: null } as const
    expect(toPurchaseQuery({ ...base, period: NO_PERIOD })).toEqual({})
    expect(toPurchaseQuery({ ...base, period: { preset: 'hoje', start: null, end: null } })).toEqual({ periodo: 'hoje' })
    expect(toPurchaseQuery({ ...base, period: { preset: 'mes', start: '2026-12-01', end: '2026-12-19' } })).toEqual({ periodo: 'mes' })
    const custom = { preset: 'personalizado', start: '2026-12-01', end: '2026-12-19' } as const
    expect(toPurchaseQuery({ ...base, period: custom, supplierId: SUPPLIER })).toEqual({
      periodo: 'personalizado',
      de: '2026-12-01',
      ate: '2026-12-19',
      fornecedor: SUPPLIER,
    })
    expect(toPurchaseQuery({ ...base, tab: 'drafts', period: custom })).toEqual({ aba: 'rascunhos' })
    expect(readPurchaseQuery({ aba: 'rascunhos', periodo: 'hoje', fornecedor: SUPPLIER })).toMatchObject({ period: NO_PERIOD, supplierId: null })
  })

  it('asks the API the days of each preset, in the day of São Paulo', () => {
    // case 11b: 2026-12-19 02:00 UTC is still 18/12 in São Paulo
    const base = { tab: 'purchases', status: 'all', search: '', page: 1, supplierId: SUPPLIER } as const
    const now = new Date('2026-12-19T15:00:00Z')
    const ask = (period: (typeof NO_PERIOD) | { preset: 'hoje' | '7-dias' | 'mes' | 'personalizado'; start: string | null; end: string | null }, at = now) =>
      toPurchaseParams({ ...base, period }, 20, at)
    expect(ask(NO_PERIOD)).toEqual({ page: 1, page_size: 20, supplier_id: SUPPLIER })
    expect(ask({ preset: 'hoje', start: null, end: null })).toMatchObject({ date_from: '2026-12-19', date_to: '2026-12-19' })
    expect(ask({ preset: '7-dias', start: null, end: null })).toMatchObject({ date_from: '2026-12-13', date_to: '2026-12-19' })
    expect(ask({ preset: 'mes', start: null, end: null })).toMatchObject({ date_from: '2026-12-01', date_to: '2026-12-19' })
    expect(ask({ preset: 'personalizado', start: '2026-11-03', end: '2026-11-20' })).toMatchObject({ date_from: '2026-11-03', date_to: '2026-11-20' })
    expect(ask({ preset: 'hoje', start: null, end: null }, new Date('2026-12-19T02:00:00Z'))).toMatchObject({ date_from: '2026-12-18', date_to: '2026-12-18' })
    expect(toPurchaseParams({ ...base, tab: 'drafts', period: { preset: 'hoje', start: null, end: null } }, 20, now)).toEqual({ page: 1, page_size: 20, status: 'draft' })
  })
})
