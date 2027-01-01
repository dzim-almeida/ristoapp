// The filters of the "Ver todos" pages in the address (Dashboard 15 §5), beside the period. The names in the URL are in
// Portuguese; what the page does not know, or is the default, is left out.
import { z } from 'zod'

import { SEARCH_MAX_LENGTH } from '../constants'
import type { DishesFilters, ItemsFilters, PricesFilters, SuppliersFilters } from '../types'

export type ListName = 'items' | 'dishes' | 'prices' | 'suppliers'

interface SortsOf {
  items: NonNullable<ItemsFilters['sort']>
  dishes: NonNullable<DishesFilters['sort']>
  prices: NonNullable<PricesFilters['sort']>
  suppliers: NonNullable<SuppliersFilters['sort']>
}
export interface ListSort<Sort extends string = string> {
  /** In the URL. */
  key: string
  label: string
  /** In the API. */
  sort: Sort
}

/** The first one of each page is its default. */
export const LIST_SORTS: { [Name in ListName]: ListSort<SortsOf[Name]>[] } = {
  items: [
    { key: 'maior-cmv', label: 'Maior CMV', sort: '-cmv' },
    { key: 'menor-cmv', label: 'Menor CMV', sort: 'cmv' },
    { key: 'maior-estoque', label: 'Maior estoque final', sort: '-closing_value' },
    { key: 'maior-compra', label: 'Maior compra', sort: '-purchases_value' },
    { key: 'nome', label: 'Nome', sort: 'name' },
  ],
  dishes: [
    { key: 'maior-cmv', label: 'Maior CMV %', sort: '-cmv_percent' },
    { key: 'menor-cmv', label: 'Menor CMV %', sort: 'cmv_percent' },
    { key: 'maior-custo', label: 'Maior custo', sort: '-cost' },
    { key: 'mais-vendidos', label: 'Mais vendidos', sort: '-sold' },
    { key: 'nome', label: 'Nome', sort: 'name' },
  ],
  prices: [
    { key: 'maior-diferenca', label: 'Maior diferença', sort: '-difference' },
    { key: 'maior-aumento', label: 'Maior aumento', sort: '-change_percent' },
    { key: 'maior-baixa', label: 'Maior baixa', sort: 'change_percent' },
    { key: 'nome', label: 'Nome', sort: 'name' },
  ],
  suppliers: [
    { key: 'maior-compra', label: 'Maior compra', sort: '-purchases_value' },
    { key: 'maior-pago-acima', label: 'Maior valor pago acima', sort: '-overpaid_value' },
    { key: 'nome', label: 'Nome', sort: 'name' },
  ],
}

/** The filters of the four pages; each one uses its own, and the others stay at their default. */
export interface ListFilters {
  search: string
  /** The `key` of one of LIST_SORTS. */
  sort: string
  page: number
  groupId: string | null
  byGroup: boolean
  outOfChart: boolean
  direction: 'up' | 'down' | null
}

const DIRECTIONS = { aumentos: 'up', baixas: 'down' } as const

const querySchema = z.object({
  busca: z.string().transform((text) => text.trim().slice(0, SEARCH_MAX_LENGTH)).catch(''),
  ordem: z.string().catch(''),
  pagina: z.coerce.number().int().min(1).max(100_000).catch(1),
  grupo: z.uuid().nullable().catch(null),
  ver: z.literal('grupos').nullable().catch(null),
  fora: z.literal('1').nullable().catch(null),
  direcao: z.enum(['aumentos', 'baixas']).nullable().catch(null),
}) // prettier-ignore

/** route.query → filters. From a repeated parameter the first value counts. */
export function readListQuery(list: ListName, query: Record<string, unknown>): ListFilters {
  const first = Object.fromEntries(Object.entries(query).map(([key, value]) => [key, Array.isArray(value) ? value[0] : value]))
  const { busca, ordem, pagina, grupo, ver, fora, direcao } = querySchema.parse(first)
  const sorts: ListSort[] = LIST_SORTS[list]
  return {
    search: busca,
    sort: sorts.find(({ key }) => key === ordem)?.key ?? sorts[0]!.key,
    page: pagina,
    groupId: list === 'items' ? grupo : null,
    byGroup: list === 'items' && ver !== null,
    outOfChart: list === 'dishes' && fora !== null,
    direction: list === 'prices' && direcao ? DIRECTIONS[direcao] : null,
  }
}

/** Only what is not the default, for a short address. */
export function toListQuery(list: ListName, filters: ListFilters): Record<string, string> {
  const { search, sort, page, groupId, byGroup, outOfChart, direction } = filters
  return {
    ...(byGroup && { ver: 'grupos' }),
    ...(search && { busca: search }),
    ...(groupId && { grupo: groupId }),
    ...(outOfChart && { fora: '1' }),
    ...(direction && { direcao: direction === 'up' ? 'aumentos' : 'baixas' }),
    ...(sort !== LIST_SORTS[list][0]!.key && { ordem: sort }),
    ...(page > 1 && { pagina: String(page) }),
  }
}

/** The order as the API names it. */
export function apiSort<Name extends ListName>(list: Name, key: string): SortsOf[Name] {
  const sorts = LIST_SORTS[list]
  return (sorts.find((each) => each.key === key) ?? sorts[0]!).sort
}
