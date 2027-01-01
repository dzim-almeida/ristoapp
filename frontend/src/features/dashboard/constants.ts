import type { PeriodParams, Unit } from './types'

/** Rows of a page of "Ver todos". */
export const LIST_PAGE_SIZE = 20
export const SEARCH_DEBOUNCE_MS = 300
/** The limit of the API. */
export const SEARCH_MAX_LENGTH = 120

/** Items shown under an open group of the CMV table; the rest is in "Por insumo". */
export const GROUP_ITEMS_PAGE_SIZE = 5

type QueryRoute = 'periods' | 'cmv' | 'items' | 'dishes' | 'dishes/chart' | 'purchases' | 'prices' | 'suppliers'

export const dashboardKeys = {
  all: ['dashboard'] as const,
  of: (route: QueryRoute, period: PeriodParams, ...filters: unknown[]) => ['dashboard', route, period, ...filters] as const,
}

// --- Colors by meaning (Dashboard 07 §6.2) ---------------------------------------------------------

/** Classes of each token of the charts, written in full for Tailwind to find them. `on`: the text over it. */
export const CHART_COLORS = {
  red: { bg: 'bg-chart-red', fill: 'fill-chart-red', stroke: 'stroke-chart-red', border: 'border-chart-red', on: 'text-white' },
  sky: { bg: 'bg-chart-sky', fill: 'fill-chart-sky', stroke: 'stroke-chart-sky', border: 'border-chart-sky', on: 'text-white' },
  forest: { bg: 'bg-chart-forest', fill: 'fill-chart-forest', stroke: 'stroke-chart-forest', border: 'border-chart-forest', on: 'text-white' },
  amber: { bg: 'bg-chart-amber', fill: 'fill-chart-amber', stroke: 'stroke-chart-amber', border: 'border-chart-amber', on: 'text-text-strong' },
  indigo: { bg: 'bg-chart-indigo', fill: 'fill-chart-indigo', stroke: 'stroke-chart-indigo', border: 'border-chart-indigo', on: 'text-white' },
  mint: { bg: 'bg-chart-mint', fill: 'fill-chart-mint', stroke: 'stroke-chart-mint', border: 'border-chart-mint', on: 'text-text-strong' },
  lilac: { bg: 'bg-chart-lilac', fill: 'fill-chart-lilac', stroke: 'stroke-chart-lilac', border: 'border-chart-lilac', on: 'text-text-strong' },
  slate: { bg: 'bg-chart-slate', fill: 'fill-chart-slate', stroke: 'stroke-chart-slate', border: 'border-chart-slate', on: 'text-white' },
  cream: { bg: 'bg-chart-cream', fill: 'fill-chart-cream', stroke: 'stroke-chart-cream', border: 'border-chart-cream', on: 'text-text-strong' },
  ice: { bg: 'bg-chart-ice', fill: 'fill-chart-ice', stroke: 'stroke-chart-ice', border: 'border-chart-ice', on: 'text-text-strong' },
  teal: { bg: 'bg-chart-teal', fill: 'fill-chart-teal', stroke: 'stroke-chart-teal', border: 'border-chart-teal', on: 'text-text-strong' },
  gray: { bg: 'bg-chart-gray', fill: 'fill-chart-gray', stroke: 'stroke-chart-gray', border: 'border-chart-gray', on: 'text-white' },
  silver: { bg: 'bg-chart-silver', fill: 'fill-chart-silver', stroke: 'stroke-chart-silver', border: 'border-chart-silver', on: 'text-text-strong' },
  green: { bg: 'bg-chart-green', fill: 'fill-chart-green', stroke: 'stroke-chart-green', border: 'border-chart-green', on: 'text-text-strong' },
} as const

export type ChartColor = keyof typeof CHART_COLORS

export const GROUP_COLORS = {
  /** By `color_position`, 1 to 10: a group keeps its color in every period. */
  positions: ['red', 'sky', 'forest', 'amber', 'indigo', 'mint', 'lilac', 'slate', 'cream', 'ice'],
  preparations: 'teal',
  removed: 'silver',
} as const satisfies { positions: ChartColor[]; preparations: ChartColor; removed: ChartColor }

interface PathColor {
  color: ChartColor
  /** What nobody recorded is hatched. */
  hatched?: boolean
}

export const PATH_COLORS = {
  sales: { color: 'sky' },
  production: { color: 'teal' },
  losses: { color: 'red' },
  adjustments: { color: 'amber' },
  unexplained: { color: 'red', hatched: true },
  /** "Não explicado" while there are no sales to compare. */
  unrecorded: { color: 'sky', hatched: true },
} as const satisfies Record<string, PathColor>

export const LOSS_CAUSES: Record<string, { label: string; color: ChartColor }> = {
  spoiled: { label: 'Estragou', color: 'red' },
  prep_error: { label: 'Erro de preparo', color: 'amber' },
  unknown: { label: 'Sem causa informada', color: 'gray' },
  dropped: { label: 'Queda ou quebra', color: 'sky' },
  other: { label: 'Outro', color: 'mint' },
  contamination: { label: 'Contaminação', color: 'indigo' },
  expired: { label: 'Vencida', color: 'lilac' },
}

export const SUPPLIER_COLORS = {
  positions: ['sky', 'forest', 'amber', 'indigo', 'mint'],
  others: 'slate',
  without: 'silver',
} as const satisfies { positions: ChartColor[]; others: ChartColor; without: ChartColor }

/** Fill of a dish by the `health` of the API, the same rule of the recipes (Dashboard 12 D1). */
export const HEALTH_COLORS = { profitable: 'fill-chart-forest', balanced: 'fill-text-body', alert: 'fill-primary' } as const

// --- Texts -----------------------------------------------------------------------------------------

export const UNIT_LABELS: Record<Unit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

/** True both when the prices are the same and when nothing was bought before to compare with. */
export const NO_PRICES = 'Nenhuma diferença de preço para mostrar. Só entram insumos comprados antes e agora, por preços diferentes.'

// --- Destinations, by the name of the route (Dashboard 07 §6.3) ------------------------------------

export const ROUTES = {
  overview: 'painel-visao-geral',
  countResult: 'contagem-resultado',
  newCount: 'contagem-nova',
  periodCmv: 'contagem-cmv',
  cycle: 'contagem-ciclo',
  movements: 'movimentacoes',
  newPosting: 'vendas-novo',
  posting: 'vendas-lancamento',
  item: 'estoque-insumo',
  recipe: 'ficha-tecnica',
  supplier: 'compras-fornecedor',
  allItems: 'painel-insumos',
  allDishes: 'painel-pratos',
  allPrices: 'painel-precos',
  allSuppliers: 'painel-fornecedores',
} as const
