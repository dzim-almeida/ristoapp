// Filters of the recipe category list kept in the URL (Tech-spec 05 §8.2, as Inventory 06).
import { z } from 'zod'

import type { RecipeCategoryFilters } from '../types'
import { RECIPE_CATEGORY_NAME_MAX } from './category.schema'

export const recipeCategoryQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(RECIPE_CATEGORY_NAME_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, RECIPE_CATEGORY_NAME_MAX))
    .default(''),
  status: z.enum(['active', 'inactive']).nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

/** route.query → filters. From a repeated parameter the first value counts. */
export function readRecipeCategoryQuery(query: Record<string, unknown>): RecipeCategoryFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = recipeCategoryQuerySchema.parse({
    busca: first(query.busca),
    status: first(query.status),
    pagina: first(query.pagina),
  })
  return { search: parsed.busca, status: parsed.status, page: parsed.pagina }
}

/** filters → route.query, without the empty ones. */
export function toRecipeCategoryQuery(filters: RecipeCategoryFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.status) query.status = filters.status
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
