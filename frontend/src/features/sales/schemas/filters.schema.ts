// Filters of the history kept in the URL, in Portuguese like the movements ones (Sales 10 §8, D2).
// The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import { SEARCH_MAX } from '../constants'
import type { PostingSource, PostingStatus, PostingsFilters, ShortfallReasonFilter, ShortfallsFilters } from '../types'

const STATUS_FROM_URL = { confirmado: 'confirmed', estornado: 'reversed' } as const satisfies Record<string, PostingStatus>
const SOURCE_FROM_URL = { arquivo: 'file', manual: 'manual' } as const satisfies Record<string, PostingSource>
const STATUS_TO_URL: Record<PostingStatus, keyof typeof STATUS_FROM_URL> = { confirmed: 'confirmado', reversed: 'estornado' }
const SOURCE_TO_URL: Record<PostingSource, keyof typeof SOURCE_FROM_URL> = { file: 'arquivo', manual: 'manual' }

export const postingsQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SEARCH_MAX))
    .default(''),
  situacao: z.enum(['confirmado', 'estornado']).nullable().catch(null).default(null),
  origem: z.enum(['arquivo', 'manual']).nullable().catch(null).default(null),
  periodo: z.enum(['mes', '30-dias', '90-dias']).nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

/** route.query → filters. From a repeated parameter the first value counts. */
export function readPostingsQuery(query: Record<string, unknown>): PostingsFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = postingsQuerySchema.parse({
    busca: first(query.busca),
    situacao: first(query.situacao),
    origem: first(query.origem),
    periodo: first(query.periodo),
    pagina: first(query.pagina),
  })
  return {
    search: parsed.busca,
    status: parsed.situacao ? STATUS_FROM_URL[parsed.situacao] : null,
    source: parsed.origem ? SOURCE_FROM_URL[parsed.origem] : null,
    period: parsed.periodo,
    page: parsed.pagina,
  }
}

/** filters → route.query, without the defaults: /vendas alone is the whole history. */
export function toPostingsQuery(filters: PostingsFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.status) query.situacao = STATUS_TO_URL[filters.status]
  if (filters.source) query.origem = SOURCE_TO_URL[filters.source]
  if (filters.period) query.periodo = filters.period
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}

// --- shortfalls (Sales 15 §5): ?busca=&motivo=sem-saldo|lote-vencido&pagina= -------------------------

const REASON_FROM_URL = { 'sem-saldo': 'NO_STOCK', 'lote-vencido': 'ONLY_EXPIRED' } as const satisfies Record<string, ShortfallReasonFilter>
const REASON_TO_URL: Record<ShortfallReasonFilter, keyof typeof REASON_FROM_URL> = { NO_STOCK: 'sem-saldo', ONLY_EXPIRED: 'lote-vencido' }

export const shortfallsQuerySchema = z.object({
  busca: postingsQuerySchema.shape.busca,
  motivo: z.enum(['sem-saldo', 'lote-vencido']).nullable().catch(null).default(null),
  pagina: postingsQuerySchema.shape.pagina,
})

export function readShortfallsQuery(query: Record<string, unknown>): ShortfallsFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = shortfallsQuerySchema.parse({ busca: first(query.busca), motivo: first(query.motivo), pagina: first(query.pagina) })
  return { search: parsed.busca, reason: parsed.motivo ? REASON_FROM_URL[parsed.motivo] : null, page: parsed.pagina }
}

export function toShortfallsQuery(filters: ShortfallsFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.reason) query.motivo = REASON_TO_URL[filters.reason]
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
