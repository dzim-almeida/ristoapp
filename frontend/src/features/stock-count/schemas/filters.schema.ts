// Tab and filters of the overview kept in the URL, in Portuguese like the movements and sales ones
// (Stock-Count 07 §8). The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import { SEARCH_MAX } from '../constants'
import type {
  ExecutionOriginFilter,
  ExecutionsFilters,
  GroupsFilters,
  GroupStatusFilter,
  HistoryFilters,
  HistoryPeriod,
  Divergence,
  ItemsFilters,
  ItemsTab,
  ResultFilters,
  ExecutionStatusFilter,
  Frequency,
  OverviewFilters,
  PeriodPreset,
  RoutineSituation,
  RoutinesFilters,
} from '../types'

/** Each pair: the word in the URL → the value of the app. */
// Contagens first and the default (Stock-Count 14 §6.5); an old link with `aba=execucoes` falls on it
const TAB = { contagens: 'executions', rotinas: 'routines' } as const
const FREQUENCY = { diaria: 'daily', semanal: 'weekly', quinzenal: 'biweekly', mensal: 'monthly' } as const satisfies Record<
  string,
  Frequency
>
const SITUATION = {
  programada: 'scheduled',
  'em-andamento': 'in_progress',
  aguardando: 'awaiting_validation',
  pausada: 'paused',
} as const satisfies Record<string, RoutineSituation>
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
  aba: z.enum(words(TAB)).catch('contagens').default('contagens'),
  busca: searchSchema,
  grupo: idSchema,
  frequencia: optional(FREQUENCY),
  responsavel: idSchema,
  situacao: z.string().nullable().catch(null).default(null),
  origem: optional(ORIGIN),
  periodo: optional(PERIOD),
  pagina: pageSchema,
})

const ROUTINES_DEFAULTS: RoutinesFilters = { search: '', groupId: null, frequency: null, responsibleId: null, situation: null, page: 1 }
const EXECUTIONS_DEFAULTS: ExecutionsFilters = { search: '', origin: null, responsibleId: null, status: null, period: null, page: 1 }

/** The word of `situacao` is read against the open tab: "em-andamento" exists in both. */
function fromMap<T extends Record<string, string>>(map: T, word: string | null): T[keyof T] | null {
  return word !== null && Object.hasOwn(map, word) ? (map[word as keyof T] as T[keyof T]) : null
}

/** route.query → the tab and its filters. From a repeated parameter the first value counts. */
export function readOverviewQuery(query: Record<string, unknown>): OverviewFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = overviewQuerySchema.parse(Object.fromEntries(Object.keys(overviewQuerySchema.shape).map((key) => [key, first(query[key])])))
  const tab = TAB[parsed.aba]
  if (tab === 'routines') {
    return {
      tab,
      routines: {
        search: parsed.busca,
        groupId: parsed.grupo,
        frequency: parsed.frequencia ? FREQUENCY[parsed.frequencia] : null,
        responsibleId: parsed.responsavel,
        situation: fromMap(SITUATION, parsed.situacao),
        page: parsed.pagina,
      },
      executions: EXECUTIONS_DEFAULTS,
    }
  }
  return {
    tab,
    routines: ROUTINES_DEFAULTS,
    executions: {
      search: parsed.busca,
      origin: parsed.origem ? ORIGIN[parsed.origem] : null,
      responsibleId: parsed.responsavel,
      status: fromMap(STATUS, parsed.situacao),
      period: parsed.periodo ? PERIOD[parsed.periodo] : null,
      page: parsed.pagina,
    },
  }
}

const FREQUENCY_WORD = invert(FREQUENCY)
const SITUATION_WORD = invert(SITUATION)
const ORIGIN_WORD = invert(ORIGIN)
const STATUS_WORD = invert(STATUS)
const PERIOD_WORD = invert(PERIOD)

/** The tab and its filters → route.query, without the defaults: /contagem alone is the Contagens tab. */
export function toOverviewQuery(filters: OverviewFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.tab === 'routines') {
    const routines = filters.routines
    query.aba = 'rotinas'
    if (routines.search) query.busca = routines.search
    if (routines.groupId) query.grupo = routines.groupId
    if (routines.frequency) query.frequencia = FREQUENCY_WORD[routines.frequency]
    if (routines.responsibleId) query.responsavel = routines.responsibleId
    if (routines.situation) query.situacao = SITUATION_WORD[routines.situation]
    if (routines.page > 1) query.pagina = String(routines.page)
    return query
  }
  const executions = filters.executions
  if (executions.search) query.busca = executions.search
  if (executions.origin) query.origem = ORIGIN_WORD[executions.origin]
  if (executions.responsibleId) query.responsavel = executions.responsibleId
  if (executions.status) query.situacao = STATUS_WORD[executions.status]
  if (executions.period) query.periodo = PERIOD_WORD[executions.period]
  if (executions.page > 1) query.pagina = String(executions.page)
  return query
}

export { EXECUTIONS_DEFAULTS, ROUTINES_DEFAULTS }

// --- groups (Stock-Count 08 §8): ?busca=&categoria=<uuid>&situacao=ativo|inativo&pagina= ------------

const GROUP_STATUS = { ativo: 'active', inativo: 'inactive' } as const satisfies Record<string, GroupStatusFilter>
const GROUP_STATUS_WORD = invert(GROUP_STATUS)

export const groupsQuerySchema = z.object({
  busca: searchSchema,
  categoria: idSchema,
  situacao: optional(GROUP_STATUS),
  pagina: pageSchema,
})

/** route.query → the filters of the groups list. From a repeated parameter the first value counts. */
export function readGroupsQuery(query: Record<string, unknown>): GroupsFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = groupsQuerySchema.parse({
    busca: first(query.busca),
    categoria: first(query.categoria),
    situacao: first(query.situacao),
    pagina: first(query.pagina),
  })
  return {
    search: parsed.busca,
    categoryId: parsed.categoria,
    status: parsed.situacao ? GROUP_STATUS[parsed.situacao] : null,
    page: parsed.pagina,
  }
}

/** The filters → route.query, without the defaults: /contagem/grupos alone is every group. */
export function toGroupsQuery(filters: GroupsFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.categoryId) query.categoria = filters.categoryId
  if (filters.status) query.situacao = GROUP_STATUS_WORD[filters.status]
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}

// --- history of a routine (Stock-Count 09 §8): ?periodo=30-dias|90-dias|todo&responsavel=&situacao=&pagina=

const HISTORY_PERIOD = { '30-dias': 'last-30', '90-dias': 'last-90', todo: 'all' } as const satisfies Record<string, HistoryPeriod>
const HISTORY_PERIOD_WORD = invert(HISTORY_PERIOD)

export const historyQuerySchema = z.object({
  periodo: z.enum(words(HISTORY_PERIOD)).catch('30-dias').default('30-dias'),
  responsavel: idSchema,
  situacao: optional(STATUS),
  pagina: pageSchema,
})

export const HISTORY_DEFAULTS: HistoryFilters = { period: 'last-30', responsibleId: null, status: null, page: 1 }

/** route.query → the filters of the history. From a repeated parameter the first value counts. */
export function readHistoryQuery(query: Record<string, unknown>): HistoryFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = historyQuerySchema.parse({
    periodo: first(query.periodo),
    responsavel: first(query.responsavel),
    situacao: first(query.situacao),
    pagina: first(query.pagina),
  })
  return {
    period: HISTORY_PERIOD[parsed.periodo],
    responsibleId: parsed.responsavel,
    status: parsed.situacao ? STATUS[parsed.situacao] : null,
    page: parsed.pagina,
  }
}

/** The filters → route.query, without the defaults (30 days, page 1). */
export function toHistoryQuery(filters: HistoryFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.period !== 'last-30') query.periodo = HISTORY_PERIOD_WORD[filters.period]
  if (filters.responsibleId) query.responsavel = filters.responsibleId
  if (filters.status) query.situacao = STATUS_WORD[filters.status]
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
