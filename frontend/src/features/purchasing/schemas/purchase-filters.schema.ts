// Filters of the purchase list kept in the URL (Purchasing 05 §7.2), as the supplier list does
import { z } from 'zod'

import { PURCHASES_PAGE_SIZE } from '../constants'
import type { PurchaseFilters } from '../types'
import { purchasePeriodDays } from '../utils'
import { PURCHASE_SEARCH_MAX } from './purchase.schema'

export const purchaseQuerySchema = z.object({
  aba: z.enum(['rascunhos']).optional().catch(undefined), // anything else = the "Compras" tab
  situacao: z.enum(['feitas', 'concluidas', 'canceladas']).optional().catch(undefined), // only in the Compras tab
  busca: z
    .string()
    .trim()
    .max(PURCHASE_SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, PURCHASE_SEARCH_MAX))
    .default(''),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
  periodo: z.enum(['hoje', '7-dias', 'mes', 'personalizado']).optional().catch(undefined), // only in the Compras tab; none = the whole period
  de: z.iso.date().optional().catch(undefined), // the days of "personalizado" (as Movimentações)
  ate: z.iso.date().optional().catch(undefined),
  fornecedor: z.uuid().optional().catch(undefined), // only in the Compras tab
})

const STATUS_FROM_URL = { feitas: 'placed', concluidas: 'completed', canceladas: 'cancelled' } as const
const STATUS_TO_URL = { placed: 'feitas', completed: 'concluidas', cancelled: 'canceladas' } as const

const NO_PERIOD: PurchaseFilters['period'] = { preset: 'todo', start: null, end: null }

/** "personalizado" needs both days, the end not before the start: otherwise it is the whole period. */
function readPeriod({ periodo, de, ate }: Pick<z.infer<typeof purchaseQuerySchema>, 'periodo' | 'de' | 'ate'>): PurchaseFilters['period'] {
  if (!periodo) return NO_PERIOD
  if (periodo !== 'personalizado') return { preset: periodo, start: null, end: null }
  return de && ate && ate >= de ? { preset: periodo, start: de, end: ate } : NO_PERIOD
}

/** route.query → filters. From a repeated parameter the first value counts. */
export function readPurchaseQuery(query: Record<string, unknown>): PurchaseFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = purchaseQuerySchema.parse({
    aba: first(query.aba),
    situacao: first(query.situacao),
    busca: first(query.busca),
    pagina: first(query.pagina),
    periodo: first(query.periodo),
    de: first(query.de),
    ate: first(query.ate),
    fornecedor: first(query.fornecedor),
  })
  const tab = parsed.aba === 'rascunhos' ? 'drafts' : 'purchases'
  return {
    tab,
    // The status filter only exists in the Compras tab
    status: tab === 'purchases' && parsed.situacao ? STATUS_FROM_URL[parsed.situacao] : 'all',
    search: parsed.busca,
    page: parsed.pagina,
    period: tab === 'purchases' ? readPeriod(parsed) : NO_PERIOD,
    supplierId: tab === 'purchases' ? (parsed.fornecedor ?? null) : null,
  }
}

/** filters → route.query, without the empty ones. */
export function toPurchaseQuery(filters: PurchaseFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.tab === 'drafts') query.aba = 'rascunhos'
  if (filters.tab === 'purchases' && filters.status !== 'all') query.situacao = STATUS_TO_URL[filters.status]
  if (filters.search) query.busca = filters.search
  if (filters.tab === 'purchases') {
    if (filters.period.preset !== 'todo') query.periodo = filters.period.preset
    if (filters.period.preset === 'personalizado' && filters.period.start && filters.period.end) {
      query.de = filters.period.start
      query.ate = filters.period.end
    }
    if (filters.supplierId) query.fornecedor = filters.supplierId
  }
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}

/** filters → API query: the draft tab asks `status=draft`; the Compras tab sends the status only when set, and the days of the period relative to `now`. */
export function toPurchaseParams(
  filters: PurchaseFilters,
  pageSize: number = PURCHASES_PAGE_SIZE,
  now: Date = new Date(),
): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: pageSize }
  if (filters.tab === 'drafts') params.status = 'draft'
  else if (filters.status !== 'all') params.status = filters.status
  if (filters.search) params.search = filters.search
  if (filters.tab === 'purchases') {
    const days = purchasePeriodDays(filters.period, now)
    if (days) {
      params.date_from = days.from
      params.date_to = days.to
    }
    if (filters.supplierId) params.supplier_id = filters.supplierId
  }
  return params
}
