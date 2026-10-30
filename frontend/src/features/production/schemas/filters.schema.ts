// Filters of the order list kept in the URL (Production 04 §7.2): F5 and a shared link keep
// the search. The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import { ORDER_SEARCH_MAX } from '../constants'
import type { OrdersFilters, OrderStatus } from '../types'

const DAY = /^\d{4}-\d{2}-\d{2}$/

const STATUS_FROM_URL = {
  pendentes: 'pending',
  concluidas: 'completed',
  canceladas: 'cancelled',
} as const satisfies Record<string, OrderStatus>

const STATUS_TO_URL: Record<OrderStatus, keyof typeof STATUS_FROM_URL> = {
  pending: 'pendentes',
  completed: 'concluidas',
  cancelled: 'canceladas',
}

export const ordersQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(ORDER_SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, ORDER_SEARCH_MAX))
    .default(''),
  status: z.enum(['pendentes', 'concluidas', 'canceladas']).nullable().catch(null).default(null),
  categoria: z.uuid().nullable().catch(null).default(null),
  periodo: z.enum(['todos', 'hoje', '7-dias', 'mes', 'personalizado']).catch('todos').default('todos'),
  de: z.string().regex(DAY).nullable().catch(null).default(null),
  ate: z.string().regex(DAY).nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

/** route.query → filters. From a repeated parameter the first value counts. "personalizado"
 *  without both days (or with them reversed) is "todos". */
export function readOrdersQuery(query: Record<string, unknown>): OrdersFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = ordersQuerySchema.parse({
    busca: first(query.busca),
    status: first(query.status),
    categoria: first(query.categoria),
    periodo: first(query.periodo),
    de: first(query.de),
    ate: first(query.ate),
    pagina: first(query.pagina),
  })
  const custom = parsed.periodo === 'personalizado' && parsed.de && parsed.ate && parsed.de <= parsed.ate
  return {
    search: parsed.busca,
    status: parsed.status ? STATUS_FROM_URL[parsed.status] : null,
    categoryId: parsed.categoria,
    period: custom ? 'personalizado' : parsed.periodo === 'personalizado' ? 'todos' : parsed.periodo,
    from: custom ? parsed.de : null,
    to: custom ? parsed.ate : null,
    page: parsed.pagina,
  }
}

/** filters → route.query, without the defaults: /producao alone lists every order. */
export function toOrdersQuery(filters: OrdersFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.status) query.status = STATUS_TO_URL[filters.status]
  if (filters.categoryId) query.categoria = filters.categoryId
  if (filters.period !== 'todos') query.periodo = filters.period
  if (filters.period === 'personalizado' && filters.from && filters.to) {
    query.de = filters.from
    query.ate = filters.to
  }
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
