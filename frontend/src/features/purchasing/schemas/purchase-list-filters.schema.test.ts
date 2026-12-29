import { describe, expect, it } from 'vitest'

import { readPurchaseListQuery, toPurchaseListParams, toPurchaseListQuery } from './purchase-list-filters.schema'

describe('readPurchaseListQuery (Purchasing 15 §7.1)', () => {
  it('reads an empty query as all situations, no search, page 1', () => {
    // case 8
    expect(readPurchaseListQuery({})).toEqual({ status: 'all', search: '', page: 1 })
  })

  it('reads situacao=inativas and falls back to all for an unknown value', () => {
    // case 8
    expect(readPurchaseListQuery({ situacao: 'inativas' }).status).toBe('inactive')
    expect(readPurchaseListQuery({ situacao: 'ativas' }).status).toBe('active')
    expect(readPurchaseListQuery({ situacao: 'qualquer' }).status).toBe('all')
  })

  it('sends page 0 to 1, cuts a long search and takes the first of a repeated parameter', () => {
    // case 9
    expect(readPurchaseListQuery({ pagina: '0' }).page).toBe(1)
    expect(readPurchaseListQuery({ pagina: 'abc' }).page).toBe(1)
    expect(readPurchaseListQuery({ busca: 'a'.repeat(200) }).search).toHaveLength(120)
    expect(readPurchaseListQuery({ busca: ['horti', 'outra'], pagina: ['3', '5'], situacao: ['ativas', 'inativas'] })).toEqual({
      status: 'active',
      search: 'horti',
      page: 3,
    })
  })
})

describe('toPurchaseListQuery and toPurchaseListParams', () => {
  it('writes only the filters that are set', () => {
    expect(toPurchaseListQuery({ status: 'all', search: '', page: 1 })).toEqual({})
    expect(toPurchaseListQuery({ status: 'inactive', search: 'horti', page: 2 })).toEqual({ situacao: 'inativas', busca: 'horti', pagina: '2' })
  })

  it('leaves status out for "all", sends status=active and search only when filled', () => {
    // case 10
    expect(toPurchaseListParams({ status: 'all', search: '', page: 1 })).toEqual({ page: 1, page_size: 20 })
    expect(toPurchaseListParams({ status: 'active', search: '', page: 1 })).toEqual({ page: 1, page_size: 20, status: 'active' })
    expect(toPurchaseListParams({ status: 'all', search: 'horti', page: 3 }, 10)).toEqual({ page: 3, page_size: 10, search: 'horti' })
  })
})
