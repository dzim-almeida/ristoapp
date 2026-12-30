// Filters of the recipe list kept in the URL (Tech-spec 06 §7.2): F5 and a shared link keep
// the search. The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import { RECIPE_SEARCH_MAX } from '../constants'
import type { HealthFilter, RecipesFilters, RecipeType } from '../types'

const TYPE_FROM_URL = { prato: 'final_dish', 'sub-receita': 'sub_recipe' } as const satisfies Record<string, RecipeType>
const STATUS_FROM_URL = { ativas: 'active', inativas: 'inactive' } as const
const HEALTH_FROM_URL = {
  lucrativo: 'profitable',
  equilibrado: 'balanced',
  alerta: 'alert',
  'custo-incompleto': 'incomplete',
} as const satisfies Record<string, HealthFilter>

const invert = <T extends Record<string, string>>(map: T) =>
  Object.fromEntries(Object.entries(map).map(([url, value]) => [value, url])) as { [K in keyof T as T[K]]: K }

const TYPE_TO_URL = invert(TYPE_FROM_URL)
const STATUS_TO_URL = invert(STATUS_FROM_URL)
const HEALTH_TO_URL = invert(HEALTH_FROM_URL)

const urlEnum = <T extends Record<string, string>>(map: T) =>
  z
    .enum(Object.keys(map) as [keyof T & string, ...(keyof T & string)[]])
    .nullable()
    .catch(null)
    .default(null)

export const recipesQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(RECIPE_SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, RECIPE_SEARCH_MAX))
    .default(''),
  categoria: z.uuid().nullable().catch(null).default(null),
  tipo: urlEnum(TYPE_FROM_URL),
  status: urlEnum(STATUS_FROM_URL),
  saude: urlEnum(HEALTH_FROM_URL),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

/** The `tipo` parameter of a type, to link to the form already in the tab's type (Tech-spec 21 D9). */
export const recipeTypeToUrl = (type: RecipeType): 'prato' | 'sub-receita' => TYPE_TO_URL[type]

/** The tab of an app screen is the type: absent means final dishes. The device lists every type. */
export interface RecipesQueryOptions {
  device?: boolean
}

/** route.query → filters. From a repeated parameter the first value counts. */
export function readRecipesQuery(query: Record<string, unknown>, { device = false }: RecipesQueryOptions = {}): RecipesFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = recipesQuerySchema.parse({
    busca: first(query.busca),
    categoria: first(query.categoria),
    tipo: first(query.tipo),
    status: first(query.status),
    saude: first(query.saude),
    pagina: first(query.pagina),
  })
  return {
    search: parsed.busca,
    categoryId: parsed.categoria,
    type: parsed.tipo ? TYPE_FROM_URL[parsed.tipo] : device ? null : 'final_dish',
    status: parsed.status ? STATUS_FROM_URL[parsed.status] : null,
    health: parsed.saude ? HEALTH_FROM_URL[parsed.saude] : null,
    page: parsed.pagina,
  }
}

/** filters → route.query, without the defaults: /fichas-tecnicas alone is the final dish tab. */
export function toRecipesQuery(filters: RecipesFilters, { device = false }: RecipesQueryOptions = {}): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.categoryId) query.categoria = filters.categoryId
  // In the app the default tab is not written; on the device `null` is "every type" and `prato` is a choice
  if (filters.type && (device || filters.type !== 'final_dish')) query.tipo = TYPE_TO_URL[filters.type]
  if (filters.status) query.status = STATUS_TO_URL[filters.status]
  if (filters.health) query.saude = HEALTH_TO_URL[filters.health]
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
