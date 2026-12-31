import { describe, expect, it } from 'vitest'

import { apiSort, LIST_SORTS, type ListFilters, type ListName, readListQuery, toListQuery } from './list-filters.schema'

const GROUP = '3fa85f64-5717-4562-b3fc-2c963f66afa6'
const none = (list: ListName): ListFilters => ({
  search: '', sort: LIST_SORTS[list][0]!.key, page: 1, groupId: null, byGroup: false, outOfChart: false, direction: null,
}) // prettier-ignore

describe('list filters', () => {
  // case 01
  it.each<[ListName, Record<string, string>, Partial<ListFilters>, string]>([
    ['items', { busca: 'filé', grupo: GROUP, ordem: 'maior-estoque', pagina: '3' }, { search: 'filé', groupId: GROUP, sort: 'maior-estoque', page: 3 }, '-closing_value'],
    ['items', { ver: 'grupos' }, { byGroup: true }, '-cmv'],
    ['dishes', { fora: '1', ordem: 'mais-vendidos' }, { outOfChart: true, sort: 'mais-vendidos' }, '-sold'],
    ['prices', { direcao: 'baixas', ordem: 'maior-baixa' }, { direction: 'down', sort: 'maior-baixa' }, 'change_percent'],
    ['prices', { direcao: 'aumentos' }, { direction: 'up' }, '-difference'],
    ['suppliers', { busca: 'norte', ordem: 'maior-pago-acima' }, { search: 'norte', sort: 'maior-pago-acima' }, '-overpaid_value'],
  ])('goes from the URL of %s to the filters and back (%o)', (list, query, filters, sort) => {
    const read = readListQuery(list, query)

    expect(read).toEqual({ ...none(list), ...filters })
    expect(toListQuery(list, read)).toEqual(query)
    expect(apiSort(list, read.sort)).toBe(sort)
  }) // prettier-ignore

  it.each<[ListName, Record<string, unknown>]>([
    ['items', {}],
    ['items', { grupo: 'carnes', ordem: 'mais-caro', pagina: '0', ver: 'tudo', busca: '   ' }],
    ['items', { pagina: '2.5', fora: '1', direcao: 'baixas' }],
    ['dishes', { fora: 'sim', grupo: GROUP, pagina: 'dois' }],
    ['prices', { direcao: 'lado', ver: 'grupos' }],
  ])('takes the default of %s for what it does not know (%o)', (list, query) => {
    expect(readListQuery(list, query)).toEqual(none(list))
    expect(toListQuery(list, none(list))).toEqual({})
  })

  it('takes the first of a repeated parameter, and cuts a long search', () => {
    expect(readListQuery('items', { busca: ['filé', 'costela'] }).search).toBe('filé')
    expect(readListQuery('items', { busca: 'a'.repeat(200) }).search).toHaveLength(120)
  })
})
