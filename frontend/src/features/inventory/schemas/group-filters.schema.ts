// Filters of the group list kept in the URL (Inventory 48 §6.3, Inventory 51 §6). The detail of a
// group keeps its filters on screen only (D8).
import { z } from 'zod'

import { GROUP_NAME_MAX } from './group.schema'
import type { GroupFilters } from '../types'

export const groupQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(GROUP_NAME_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, GROUP_NAME_MAX))
    .default(''),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
  // Anything but sim/nao means "all" (Inventory 51 §6)
  cmv: z.enum(['sim', 'nao']).optional().catch(undefined),
})

const CMV_FROM_URL = { sim: 'yes', nao: 'no' } as const
const CMV_TO_URL = { yes: 'sim', no: 'nao' } as const

/** route.query → filters. From a repeated parameter the first value counts. */
export function readGroupQuery(query: Record<string, unknown>): GroupFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = groupQuerySchema.parse({ busca: first(query.busca), pagina: first(query.pagina), cmv: first(query.cmv) })
  return { search: parsed.busca, page: parsed.pagina, cmv: parsed.cmv ? CMV_FROM_URL[parsed.cmv] : 'all' }
}

/** filters → route.query, without the empty ones. */
export function toGroupQuery(filters: GroupFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.cmv !== 'all') query.cmv = CMV_TO_URL[filters.cmv]
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
