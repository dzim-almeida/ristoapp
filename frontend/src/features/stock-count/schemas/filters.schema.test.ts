import { describe, expect, it } from 'vitest'

import { readOverviewQuery, toOverviewQuery } from './filters.schema'

const PERSON = '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d'

describe('overview filters in the URL', () => {
  it('reads the filters of the list', () => {
    // Stock-Count 54 · case 11
    const filters = readOverviewQuery({ situacao: 'aguardando', origem: 'rotina', pagina: '2' })

    expect(filters).toEqual({ search: '', origin: 'routine', responsibleId: null, status: 'awaiting_validation', period: null, page: 2 })
    expect(toOverviewQuery(filters)).toEqual({ situacao: 'aguardando', origem: 'rotina', pagina: '2' })
  })

  it('ignores the old tab parameter', () => {
    // Stock-Count 54 · case 10: an old link with aba=rotinas opens the list, and the URL is written without it
    const filters = readOverviewQuery({ aba: 'rotinas', busca: 'x' })

    expect(filters).toEqual({ search: 'x', origin: null, responsibleId: null, status: null, period: null, page: 1 })
    expect(toOverviewQuery(filters)).toEqual({ busca: 'x' })
  })

  it('falls back to the default of each invalid value', () => {
    // Stock-Count 07 · case 04
    const filters = readOverviewQuery({
      aba: 'outra',
      responsavel: 'not-a-uuid',
      origem: 'inventada',
      situacao: 'pausada', // a routine situation, gone with the routines
      pagina: '-3',
    })

    expect(filters).toEqual({ search: '', origin: null, responsibleId: null, status: null, period: null, page: 1 })
  })

  it('takes the first of a repeated parameter', () => {
    expect(readOverviewQuery({ busca: ['carnes', 'bebidas'] }).search).toBe('carnes')
  })

  it('writes back what it reads, without the defaults', () => {
    // Stock-Count 07 · case 04: round trip
    const query = { busca: 'CT-0031', origem: 'avulsa', responsavel: PERSON, situacao: 'em-andamento', periodo: '30-dias', pagina: '3' }

    expect(toOverviewQuery(readOverviewQuery(query))).toEqual(query)
    expect(toOverviewQuery(readOverviewQuery({}))).toEqual({})
  })
})
