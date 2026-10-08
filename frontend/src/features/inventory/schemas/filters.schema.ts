// Filters of the item list kept in the URL (Inventory 05 §7.2): F5 and a shared link keep
// the search. The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import { SEARCH_MAX } from '../constants'
import type { InventoryFilters } from '../types'
import { stockLevelFilterSchema } from './common.schema'

export const inventoryQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SEARCH_MAX))
    .default(''),
  categoria: z.uuid().nullable().catch(null).default(null),
  // Absent = active items (plan §3)
  status: z.enum(['active', 'inactive', 'all']).catch('active').default('active'),
  nivel: stockLevelFilterSchema.nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

/** route.query → filters. From a repeated parameter (?nivel=a&nivel=b) the first value counts. */
export function readInventoryQuery(query: Record<string, unknown>): InventoryFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = inventoryQuerySchema.parse({
    busca: first(query.busca),
    categoria: first(query.categoria),
    status: first(query.status),
    nivel: first(query.nivel),
    pagina: first(query.pagina),
  })
  return {
    search: parsed.busca,
    categoryId: parsed.categoria,
    status: parsed.status,
    level: parsed.nivel,
    page: parsed.pagina,
  }
}

/** filters → route.query, without the defaults: /estoque alone is the list of active items. */
export function toInventoryQuery(filters: InventoryFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.categoryId) query.categoria = filters.categoryId
  if (filters.status !== 'active') query.status = filters.status
  if (filters.level) query.nivel = filters.level
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
