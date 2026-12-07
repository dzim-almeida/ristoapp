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
