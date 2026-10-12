// Filters of the category list kept in the URL (Inventory 06 §7.3). Unlike the items, the
// default is every category, as the API (Inventory 01 §4.1): inactive ones come last, muted.
import { z } from 'zod'

import { CATEGORY_NAME_MAX } from './category.schema'
import type { CategoryFilters } from '../types'

export const categoryQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(CATEGORY_NAME_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, CATEGORY_NAME_MAX))
    .default(''),
  status: z.enum(['active', 'inactive']).nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

/** route.query → filters. From a repeated parameter the first value counts. */
export function readCategoryQuery(query: Record<string, unknown>): CategoryFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = categoryQuerySchema.parse({
    busca: first(query.busca),
    status: first(query.status),
    pagina: first(query.pagina),
  })
  return { search: parsed.busca, status: parsed.status, page: parsed.pagina }
}

/** filters → route.query, without the empty ones. */
export function toCategoryQuery(filters: CategoryFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.status) query.status = filters.status
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
