// Filters of the overview kept in the URL, in Portuguese like the movements and sales ones
// (Stock-Count 07 §8). The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import { SEARCH_MAX } from '../constants'
import type {
  ExecutionOriginFilter,
  ExecutionsFilters,
  Divergence,
  ItemsFilters,
  ItemsTab,
  ResultFilters,
  ExecutionStatusFilter,
  PeriodPreset,
} from '../types'

/** Each pair: the word in the URL → the value of the app. */
const ORIGIN = { rotina: 'routine', avulsa: 'ad_hoc', corretiva: 'correction' } as const satisfies Record<string, ExecutionOriginFilter>
const STATUS = {
  rascunho: 'draft',
  'em-andamento': 'in_progress',
  aguardando: 'awaiting_validation',
  concluida: 'completed',
  cancelada: 'cancelled',
} as const satisfies Record<string, ExecutionStatusFilter>
const PERIOD = { hoje: 'today', semana: 'week', mes: 'month', '30-dias': 'last-30' } as const satisfies Record<string, PeriodPreset>

type Words<T extends Record<string, string>> = [keyof T & string, ...(keyof T & string)[]]
const words = <T extends Record<string, string>>(map: T) => Object.keys(map) as Words<T>
const invert = <T extends Record<string, string>>(map: T) =>
  Object.fromEntries(Object.entries(map).map(([word, value]) => [value, word])) as Record<T[keyof T], keyof T & string>

const optional = <T extends Record<string, string>>(map: T) => z.enum(words(map)).nullable().catch(null).default(null)

const searchSchema = z
  .string()
  .trim()
  .max(SEARCH_MAX)
  .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SEARCH_MAX))
  .default('')
const idSchema = z.uuid().nullable().catch(null).default(null)
const pageSchema = z.coerce.number().int().min(1).catch(1).default(1)

export const overviewQuerySchema = z.object({
  busca: searchSchema,
  responsavel: idSchema,
  situacao: optional(STATUS),
  origem: optional(ORIGIN),
  periodo: optional(PERIOD),
  pagina: pageSchema,
})

export const EXECUTIONS_DEFAULTS: ExecutionsFilters = { search: '', origin: null, responsibleId: null, status: null, period: null, page: 1 }

/**
 * route.query → the filters of the executions list. From a repeated parameter the first value counts.
 * An old link with `aba=rotinas` or `aba=contagens` opens the list: the parameter is not read.
 */
export function readOverviewQuery(query: Record<string, unknown>): ExecutionsFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = overviewQuerySchema.parse(Object.fromEntries(Object.keys(overviewQuerySchema.shape).map((key) => [key, first(query[key])])))
  return {
    search: parsed.busca,
    origin: parsed.origem ? ORIGIN[parsed.origem] : null,
    responsibleId: parsed.responsavel,
    status: parsed.situacao ? STATUS[parsed.situacao] : null,
    period: parsed.periodo ? PERIOD[parsed.periodo] : null,
    page: parsed.pagina,
  }
}

const ORIGIN_WORD = invert(ORIGIN)
const STATUS_WORD = invert(STATUS)
const PERIOD_WORD = invert(PERIOD)

/** The filters → route.query, without the defaults: /contagem alone is the list without filters. */
export function toOverviewQuery(filters: ExecutionsFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.origin) query.origem = ORIGIN_WORD[filters.origin]
  if (filters.responsibleId) query.responsavel = filters.responsibleId
  if (filters.status) query.situacao = STATUS_WORD[filters.status]
  if (filters.period) query.periodo = PERIOD_WORD[filters.period]
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}


// --- items of the measurement (Stock-Count 10 §8): ?aba=todos|pendentes|contados&busca=&pagina= -----

const ITEMS_TAB = { todos: 'all', pendentes: 'pending', contados: 'counted' } as const satisfies Record<string, ItemsTab>
const ITEMS_TAB_WORD = invert(ITEMS_TAB)

export const itemsQuerySchema = z.object({
  aba: z.enum(words(ITEMS_TAB)).catch('todos').default('todos'),
  busca: searchSchema,
  pagina: pageSchema,
})

/** route.query → the tab, the search and the page of the items. */
export function readItemsQuery(query: Record<string, unknown>): ItemsFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = itemsQuerySchema.parse({ aba: first(query.aba), busca: first(query.busca), pagina: first(query.pagina) })
  return { tab: ITEMS_TAB[parsed.aba], search: parsed.busca, page: parsed.pagina }
}

/** The filters → route.query, without the defaults. */
export function toItemsQuery(filters: ItemsFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.tab !== 'all') query.aba = ITEMS_TAB_WORD[filters.tab]
  if (filters.search) query.busca = filters.search
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}

// --- result (Stock-Count 11 §8): ?busca=&grupo=&divergencia=todas|faltas|sobras|sem-divergencia|movimentados|sem-custo&pagina=

const DIVERGENCE = {
  todas: 'all',
  faltas: 'shortage',
  sobras: 'surplus',
  'sem-divergencia': 'zero',
  movimentados: 'moved',
  'sem-custo': 'no_cost',
} as const satisfies Record<string, Divergence>
const DIVERGENCE_WORD = invert(DIVERGENCE)

export const resultQuerySchema = z.object({
  busca: searchSchema,
  grupo: idSchema,
  divergencia: z.enum(words(DIVERGENCE)).catch('todas').default('todas'),
  pagina: pageSchema,
})

/** route.query → the filters of the result; "sem-custo" only for the admin (§8). */
export function readResultQuery(query: Record<string, unknown>, isAdmin: boolean): ResultFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = resultQuerySchema.parse({ busca: first(query.busca), grupo: first(query.grupo), divergencia: first(query.divergencia), pagina: first(query.pagina) })
  const divergence = DIVERGENCE[parsed.divergencia]
  return { search: parsed.busca, groupId: parsed.grupo, divergence: divergence === 'no_cost' && !isAdmin ? 'all' : divergence, page: parsed.pagina }
}

/** The filters → route.query, without the defaults. */
export function toResultQuery(filters: ResultFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.groupId) query.grupo = filters.groupId
  if (filters.divergence !== 'all') query.divergencia = DIVERGENCE_WORD[filters.divergence]
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
