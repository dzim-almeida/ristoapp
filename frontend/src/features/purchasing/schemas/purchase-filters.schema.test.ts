import { describe, expect, it } from 'vitest'

import { readPurchaseQuery, toPurchaseParams, toPurchaseQuery } from './purchase-filters.schema'

describe('purchase filters in the URL (Purchasing 05 §7.2)', () => {
  it('reads an empty query as the Compras tab, all situations, no search, page 1', () => {
    // case 1
    expect(readPurchaseQuery({})).toEqual({ tab: 'purchases', status: 'all', search: '', page: 1 })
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
    expect(toPurchaseQuery({ tab: 'purchases', status: 'all', search: '', page: 1 })).toEqual({})
    expect(toPurchaseQuery({ tab: 'drafts', status: 'all', search: 'pão', page: 3 })).toEqual({ aba: 'rascunhos', busca: 'pão', pagina: '3' })
    expect(toPurchaseQuery({ tab: 'purchases', status: 'completed', search: '', page: 1 })).toEqual({ situacao: 'concluidas' })
  })

  it('builds the API params: draft tab asks status=draft, Compras sends the status only when set', () => {
    // case 5
    expect(toPurchaseParams({ tab: 'drafts', status: 'placed', search: '', page: 1 })).toEqual({ page: 1, page_size: 20, status: 'draft' })
    expect(toPurchaseParams({ tab: 'purchases', status: 'all', search: '', page: 2 })).toEqual({ page: 2, page_size: 20 })
    expect(toPurchaseParams({ tab: 'purchases', status: 'placed', search: '42', page: 1 })).toEqual({ page: 1, page_size: 20, status: 'placed', search: '42' })
  })
})
