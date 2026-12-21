// Filters of the supplier list kept in the URL (Purchasing 01 §7.2), as the group list does
import { z } from 'zod'

import type { SupplierFilters } from '../types'
import { SUPPLIER_NAME_MAX } from './supplier.schema'

export const supplierQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(SUPPLIER_NAME_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SUPPLIER_NAME_MAX))
    .default(''),
  // Anything but ativos/inativos means "all"
  situacao: z.enum(['ativos', 'inativos']).optional().catch(undefined),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

const STATUS_FROM_URL = { ativos: 'active', inativos: 'inactive' } as const
const STATUS_TO_URL = { active: 'ativos', inactive: 'inativos' } as const

/** route.query → filters. From a repeated parameter the first value counts. */
export function readSupplierQuery(query: Record<string, unknown>): SupplierFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = supplierQuerySchema.parse({
    busca: first(query.busca),
    situacao: first(query.situacao),
    pagina: first(query.pagina),
  })
  return {
    search: parsed.busca,
    status: parsed.situacao ? STATUS_FROM_URL[parsed.situacao] : 'all',
    page: parsed.pagina,
  }
}

/** filters → route.query, without the empty ones. */
export function toSupplierQuery(filters: SupplierFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.status !== 'all') query.situacao = STATUS_TO_URL[filters.status]
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
