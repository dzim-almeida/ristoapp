import { describe, expect, it } from 'vitest'

import { readPurchaseQuery, toPurchaseParams, toPurchaseQuery } from './purchase-filters.schema'

const NO_PERIOD = { start: null, end: null }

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

  it('reads de and ate as the period; a bad date drops that end', () => {
    // case 8
    expect(readPurchaseQuery({ de: '2026-12-01', ate: '2026-12-19' }).period).toEqual({ start: '2026-12-01', end: '2026-12-19' })
    expect(readPurchaseQuery({ de: '2026-13-01', ate: '2026-12-19' }).period).toEqual({ start: null, end: '2026-12-19' })
    expect(readPurchaseQuery({ de: '2026-12-01' }).period).toEqual({ start: '2026-12-01', end: null })
  })

  it('ignores a period whose end comes before its start', () => {
    // case 9
    expect(readPurchaseQuery({ de: '2026-12-19', ate: '2026-12-01' }).period).toEqual(NO_PERIOD)
  })

  it('ignores a supplier that is not a UUID', () => {
    // case 10
    expect(readPurchaseQuery({ fornecedor: SUPPLIER }).supplierId).toBe(SUPPLIER)
    expect(readPurchaseQuery({ fornecedor: 'abc' }).supplierId).toBeNull()
  })

  it('writes and asks the period and the supplier only when set and only in the Compras tab', () => {
    // case 11
    const filters = { tab: 'purchases', status: 'all', search: '', page: 1, period: { start: '2026-12-01', end: '2026-12-19' }, supplierId: SUPPLIER } as const
    expect(toPurchaseQuery(filters)).toEqual({ de: '2026-12-01', ate: '2026-12-19', fornecedor: SUPPLIER })
    expect(toPurchaseParams(filters)).toEqual({ page: 1, page_size: 20, date_from: '2026-12-01', date_to: '2026-12-19', supplier_id: SUPPLIER })
    expect(toPurchaseQuery({ ...filters, period: { start: '2026-12-01', end: null }, supplierId: null })).toEqual({ de: '2026-12-01' })
    expect(toPurchaseQuery({ ...filters, tab: 'drafts' })).toEqual({ aba: 'rascunhos' })
    expect(toPurchaseParams({ ...filters, tab: 'drafts' })).toEqual({ page: 1, page_size: 20, status: 'draft' })
    expect(readPurchaseQuery({ aba: 'rascunhos', de: '2026-12-01', fornecedor: SUPPLIER })).toMatchObject({ period: NO_PERIOD, supplierId: null })
  })
})
