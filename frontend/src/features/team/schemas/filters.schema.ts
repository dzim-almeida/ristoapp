// Filters of the team list kept in the URL (Team 04 §7.2): F5 and a shared link keep
// the search. The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import type { TeamFilters } from '../types'
import { memberRoleSchema, memberStatusSchema } from './member.schema'

const SEARCH_MAX = 100

export const teamQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SEARCH_MAX))
    .default(''),
  cargo: memberRoleSchema.nullable().catch(null).default(null),
  status: memberStatusSchema.nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

/** route.query → filters. From a repeated parameter (?cargo=a&cargo=b) the first value counts. */
export function readTeamQuery(query: Record<string, unknown>): TeamFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = teamQuerySchema.parse({
    busca: first(query.busca),
    cargo: first(query.cargo),
    status: first(query.status),
    pagina: first(query.pagina),
  })
  return { search: parsed.busca, role: parsed.cargo, status: parsed.status, page: parsed.pagina }
}

/** filters → route.query, without the empty ones: /configuracoes/equipe alone is the full list. */
export function toTeamQuery(filters: TeamFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.role) query.cargo = filters.role
  if (filters.status) query.status = filters.status
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
