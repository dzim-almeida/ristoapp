import { describe, expect, it } from 'vitest'

import { readSupplierQuery, toSupplierQuery } from './supplier-filters.schema'

describe('supplier filters in the URL (Purchasing 01 §7.2)', () => {
  it('reads an empty query as no search, all situations, page 1', () => {
    // case 1
    expect(readSupplierQuery({})).toEqual({ search: '', status: 'all', page: 1 })
  })

  it('reads the situation: ativos, inativos and anything else', () => {
    // case 2
    expect(readSupplierQuery({ situacao: 'ativos' }).status).toBe('active')
    expect(readSupplierQuery({ situacao: 'inativos' }).status).toBe('inactive')
    expect(readSupplierQuery({ situacao: 'outra' }).status).toBe('all')
  })

  it('reads page 0 or a non-number as 1 and keeps a valid page', () => {
    // case 3
    expect(readSupplierQuery({ pagina: '0' }).page).toBe(1)
    expect(readSupplierQuery({ pagina: 'x' }).page).toBe(1)
    expect(readSupplierQuery({ pagina: '3' }).page).toBe(3)
  })

  it('cuts a search above 120 characters and takes the first of a repeated parameter', () => {
    // case 4
    expect(readSupplierQuery({ busca: 'a'.repeat(130) }).search).toHaveLength(120)
    expect(readSupplierQuery({ busca: ['alvorada', 'outra'], pagina: ['2', '3'] })).toMatchObject({
      search: 'alvorada',
      page: 2,
    })
  })

  it('leaves out of the query what is empty', () => {
    // case 5
    expect(toSupplierQuery({ search: '', status: 'all', page: 1 })).toEqual({})
    expect(toSupplierQuery({ search: ' ', status: 'all', page: 1 })).toEqual({ busca: ' ' })
    expect(toSupplierQuery({ search: 'alvorada', status: 'inactive', page: 2 })).toEqual({
      busca: 'alvorada',
      situacao: 'inativos',
      pagina: '2',
    })
  })
})
