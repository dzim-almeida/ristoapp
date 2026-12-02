// Notifications of admin and stockist (Settings 03 contract, Settings 06): the list of the
// center, the read actions and the personal preferences
import { z } from 'zod'

export const notificationKindSchema = z.enum(['stock_low', 'stock_critical', 'lot_expiring', 'lot_expired'])

export const notificationSchema = z.object({
  id: z.string(),
  kind: notificationKindSchema,
  title: z.string(),
  detail: z.string(),
  /** Lots only: when the lot expires (or expired). */
  due_at: z.string().nullable(),
  entity: z.object({ type: z.enum(['item', 'lot']), id: z.string() }),
  created_at: z.string(),
  read_at: z.string().nullable(),
})

export const notificationPreferencesSchema = z.array(
  z.object({ kind: notificationKindSchema, enabled: z.boolean(), mandatory: z.boolean() }),
)

export const readAllSchema = z.object({ updated: z.number().int() })

// --- The filter of the center in the URL (?filtro=nao-lidas&pagina=2) ------------------------

const FILTER_PARAMS = { 'nao-lidas': 'unread', lidas: 'read' } as const

const notificationQuerySchema = z.object({
  filtro: z.enum(['nao-lidas', 'lidas']).nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

export type NotificationFilter = 'all' | 'unread' | 'read'

/** route.query → filter and page; anything unknown falls back to "Todas", page 1. */
export function readNotificationQuery(query: Record<string, unknown>): { filter: NotificationFilter; page: number } {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = notificationQuerySchema.parse({ filtro: first(query.filtro), pagina: first(query.pagina) })
  return { filter: parsed.filtro ? FILTER_PARAMS[parsed.filtro] : 'all', page: parsed.pagina }
}

/** filter and page → route.query, without the defaults: /notificacoes alone is "Todas". */
export function toNotificationQuery(filter: NotificationFilter, page: number): Record<string, string> {
  const query: Record<string, string> = {}
  if (filter === 'unread') query.filtro = 'nao-lidas'
  if (filter === 'read') query.filtro = 'lidas'
  if (page > 1) query.pagina = String(page)
  return query
}
