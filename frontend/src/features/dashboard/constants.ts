// Constants of the dashboard feature. Each section has its own query (decision 37).
export const SECTION_NAMES = [
  'financial',
  'count-history',
  'stock',
  'sales-menu',
  'production-count',
  'purchases-pending',
] as const

export type SectionName = (typeof SECTION_NAMES)[number]

/** Sections and the context answer without refetching for a minute; no polling (Dashboard 07 §6). */
export const STALE_TIME_MS = 60_000

/** Closed cycles the header counts and the cycle selector of each card offers (Dashboard 01). */
export const SELECTOR_CYCLES = 8

export const dashboardKeys = {
  context: ['dashboard', 'context'] as const,
  section: (name: SectionName, query: Record<string, string>) => ['dashboard', name, query] as const,
}

/** Loss causes of the financial card (Dashboard 08 §7.5, decision D6): the six of the inventory. */
export const LOSS_CATEGORY_LABELS: Record<string, string> = {
  expired: 'Vencido',
  spoiled: 'Estragou',
  count_discard: 'Descarte da contagem',
  dropped: 'Queda ou quebra',
  cancelled_order: 'OP cancelada',
  other: 'Outras causas',
}

/** One color per cause, from the chart tokens (decision 62). An unknown cause is "other". */
export const LOSS_CATEGORY_COLORS: Record<string, string> = {
  expired: 'bg-chart-real',
  spoiled: 'bg-chart-mustard',
  count_discard: 'bg-chart-green',
  dropped: 'bg-chart-blue',
  cancelled_order: 'bg-chart-slate',
  other: 'bg-chart-grey',
}

export function lossCategoryKey(category: string): string {
  return category in LOSS_CATEGORY_LABELS ? category : 'other'
}

/** Colors of the stock donut in the order of the categories (Dashboard 09 §5.1, decision 62). */
export const DONUT_COLORS = ['bg-chart-real', 'bg-chart-green', 'bg-chart-mustard', 'bg-chart-blue', 'bg-chart-grey'] as const

/** Labels and tones of the classification of a dish (Dashboard 10 §5.2, decision 51). */
export const HEALTH_LABELS: Record<string, string> = { profitable: 'Lucrativo', balanced: 'Equilibrado', alert: 'Alerta' }
export const HEALTH_TONES: Record<string, 'success' | 'neutral' | 'danger'> = {
  profitable: 'success',
  balanced: 'neutral',
  alert: 'danger',
}
