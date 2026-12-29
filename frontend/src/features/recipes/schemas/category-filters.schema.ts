// Filters of the recipe category list kept in the URL (Tech-spec 05 §8.2, as Inventory 06).
import { z } from 'zod'

import type { RecipeCategoryFilters, RecipeGroup } from '../types'
import { RECIPE_CATEGORY_NAME_MAX } from './category.schema'

const GROUP_FROM_URL = { pratos: 'dish', producao: 'production' } as const satisfies Record<string, RecipeGroup>
const GROUP_TO_URL = { dish: 'pratos', production: 'producao' } as const satisfies Record<RecipeGroup, string>

export const recipeCategoryQuerySchema = z.object({
  grupo: z.enum(['pratos', 'producao']).catch('pratos').default('pratos'),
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
    grupo: first(query.grupo),
    busca: first(query.busca),
    status: first(query.status),
    pagina: first(query.pagina),
  })
  return { group: GROUP_FROM_URL[parsed.grupo], search: parsed.busca, status: parsed.status, page: parsed.pagina }
}

/** filters → route.query, without the empty ones. */
export function toRecipeCategoryQuery(filters: RecipeCategoryFilters): Record<string, string> {
  const query: Record<string, string> = {}
  // Pratos is the default tab: not written
  if (filters.group !== 'dish') query.grupo = GROUP_TO_URL[filters.group]
  if (filters.search) query.busca = filters.search
  if (filters.status) query.status = filters.status
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
