// Filters of the item list kept in the URL (Inventory 05 §7.2): F5 and a shared link keep
// the search. The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import { SEARCH_MAX } from '../constants'
import type { InventoryFilters, ItemKind } from '../types'
import { stockLevelFilterSchema } from './common.schema'

export const inventoryQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SEARCH_MAX))
    .default(''),
  categoria: z.uuid().nullable().catch(null).default(null),
  // Absent = every status (Inventory 05 revision 3; the API itself defaults to active)
  status: z.enum(['active', 'inactive', 'all']).catch('all').default('all'),
  nivel: stockLevelFilterSchema.nullable().catch(null).default(null),
  // Absent = every kind (Inventory 13 §6.1)
  tipo: z.enum(['bruto', 'semi-preparado']).nullable().catch(null).default(null),
  // Absent = resale and the others (Inventory 25 D2)
  revenda: z.enum(['sim', 'nao']).nullable().catch(null).default(null),
  // Absent = every item; "sem" = a balance and no average cost (Inventory 41 D2)
  custo: z.literal('sem').nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

const KIND_FROM_URL = { bruto: 'raw', 'semi-preparado': 'semi_prepared' } as const satisfies Record<string, ItemKind>
const KIND_TO_URL: Record<ItemKind, keyof typeof KIND_FROM_URL> = { raw: 'bruto', semi_prepared: 'semi-preparado' }

/** route.query → filters. From a repeated parameter (?nivel=a&nivel=b) the first value counts. */
export function readInventoryQuery(query: Record<string, unknown>): InventoryFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = inventoryQuerySchema.parse({
    busca: first(query.busca),
    categoria: first(query.categoria),
    status: first(query.status),
    nivel: first(query.nivel),
    tipo: first(query.tipo),
    revenda: first(query.revenda),
    custo: first(query.custo),
    pagina: first(query.pagina),
  })
  return {
    search: parsed.busca,
    categoryId: parsed.categoria,
    status: parsed.status,
    level: parsed.nivel,
    kind: parsed.tipo ? KIND_FROM_URL[parsed.tipo] : null,
    resale: parsed.revenda,
    withoutCost: parsed.custo === 'sem',
    page: parsed.pagina,
  }
}

/** filters → route.query, without the defaults: /estoque alone lists every item. */
export function toInventoryQuery(filters: InventoryFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.categoryId) query.categoria = filters.categoryId
  if (filters.status !== 'all') query.status = filters.status
  if (filters.level) query.nivel = filters.level
  if (filters.kind) query.tipo = KIND_TO_URL[filters.kind]
  if (filters.resale) query.revenda = filters.resale
  if (filters.withoutCost) query.custo = 'sem'
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
