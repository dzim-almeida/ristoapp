// Filters of the list of purchase lists kept in the URL (Purchasing 15 §7.1), as purchase-filters.schema.ts does
import { z } from 'zod'

import { PURCHASE_LISTS_PAGE_SIZE } from '../constants'
import type { PurchaseListFilters } from '../types'
import { PURCHASE_SEARCH_MAX } from './purchase.schema'

export const purchaseListQuerySchema = z.object({
  situacao: z.enum(['ativas', 'inativas']).optional().catch(undefined), // anything else = all of them
  busca: z
    .string()
    .trim()
    .max(PURCHASE_SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, PURCHASE_SEARCH_MAX))
    .default(''),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

const STATUS_FROM_URL = { ativas: 'active', inativas: 'inactive' } as const
const STATUS_TO_URL = { active: 'ativas', inactive: 'inativas' } as const

/** route.query → filters. From a repeated parameter the first value counts. */
export function readPurchaseListQuery(query: Record<string, unknown>): PurchaseListFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = purchaseListQuerySchema.parse({
    situacao: first(query.situacao),
    busca: first(query.busca),
    pagina: first(query.pagina),
  })
  return { status: parsed.situacao ? STATUS_FROM_URL[parsed.situacao] : 'all', search: parsed.busca, page: parsed.pagina }
}

/** filters → route.query, without the empty ones. */
export function toPurchaseListQuery(filters: PurchaseListFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.status !== 'all') query.situacao = STATUS_TO_URL[filters.status]
  if (filters.search) query.busca = filters.search
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}

/** filters → API query: `status` only when not "all", `search` only when filled. */
export function toPurchaseListParams(
  filters: PurchaseListFilters,
  pageSize: number = PURCHASE_LISTS_PAGE_SIZE,
): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: pageSize }
  if (filters.status !== 'all') params.status = filters.status
  if (filters.search) params.search = filters.search
  return params
}
