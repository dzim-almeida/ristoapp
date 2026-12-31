// Filters of the history kept in the URL, in Portuguese like the movements ones (Sales 10 §8, D2).
// The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import { SEARCH_MAX } from '../constants'
import type { PostingSource, PostingStatus, PostingsFilters } from '../types'

/** "estornado" stays as a synonym, so saved links keep working (Sales 21 D4). */
const STATUS_FROM_URL = { confirmado: 'confirmed', cancelado: 'reversed', estornado: 'reversed' } as const satisfies Record<
  string,
  PostingStatus
>
const SOURCE_FROM_URL = { arquivo: 'file', manual: 'manual' } as const satisfies Record<string, PostingSource>
const STATUS_TO_URL: Record<PostingStatus, keyof typeof STATUS_FROM_URL> = { confirmed: 'confirmado', reversed: 'cancelado' }
const SOURCE_TO_URL: Record<PostingSource, keyof typeof SOURCE_FROM_URL> = { file: 'arquivo', manual: 'manual' }

export const postingsQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SEARCH_MAX))
    .default(''),
  situacao: z.enum(['confirmado', 'cancelado', 'estornado']).nullable().catch(null).default(null),
  origem: z.enum(['arquivo', 'manual']).nullable().catch(null).default(null),
  periodo: z.enum(['mes', 'mes-passado', '30-dias', '90-dias']).nullable().catch(null).default(null),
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
