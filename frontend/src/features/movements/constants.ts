import type { BadgeTone, IconTileTone, SelectOption } from '@/shared/components'

import type { MovementOrigin, MovementsQuery, MovementType, MovementTypeFilter, Period, PeriodPreset, Unit } from './types'

/**
 * Query keys start with 'inventory': one invalidation of ['inventory'] after a movement
 * reaches the stock screens and these, without one feature importing the other (D1).
 */
export const movementsKeys = {
  all: ['inventory', 'movements'] as const,
  list: (query: MovementsQuery) => ['inventory', 'movements', 'list', query] as const,
  summary: (period: Period) => ['inventory', 'movements', 'summary', period] as const,
  categoryOptions: ['inventory', 'movements', 'category-options'] as const,
  itemSearch: (term: string) => ['inventory', 'movements', 'item-search', term] as const,
  item: (itemId: string) => ['inventory', 'movements', 'item', itemId] as const,
}

export const MOVEMENTS_PAGE_SIZE = 20
export const SEARCH_MAX = 120
export const SEARCH_DEBOUNCE_MS = 300

/** URL word → API type (Transactions 05 §7.2). */
export const TYPE_FILTERS: Record<MovementTypeFilter, MovementType> = {
  entrada: 'purchase',
  'entrada-producao': 'production_output',
  saida: 'production_use',
  perda: 'waste',
  ajuste: 'stock_adjustment',
  estorno: 'reversal',
  'saldo-inicial': 'initial_balance',
  'consumo-venda': 'sale_consumption',
}

export const TYPE_LABELS: Record<MovementType, string> = {
  purchase: 'Entrada',
  production_use: 'Saída',
  waste: 'Perda',
  stock_adjustment: 'Ajuste',
  reversal: 'Estorno',
  initial_balance: 'Saldo inicial',
  production_output: 'Entrada de produção',
  sale_consumption: 'Consumo por venda',
}

export const TYPE_TONES: Record<MovementType, BadgeTone> = {
  purchase: 'success',
  production_use: 'neutral',
  waste: 'danger',
  stock_adjustment: 'info',
  reversal: 'amber',
  initial_balance: 'brand',
  // Apart from the purchase (green) without a new tone (Transactions 12 D4)
  production_output: 'violet',
  // The same nature as the Saída; the label tells them apart (Transactions 17 D4)
  sale_consumption: 'neutral',
}

export const TYPE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os tipos' },
  { value: 'entrada', label: 'Entrada' },
  { value: 'entrada-producao', label: 'Entrada de produção' },
  { value: 'saida', label: 'Saída' },
  { value: 'consumo-venda', label: 'Consumo por venda' },
  { value: 'perda', label: 'Perda' },
  { value: 'ajuste', label: 'Ajuste' },
  { value: 'estorno', label: 'Estorno' },
  { value: 'saldo-inicial', label: 'Saldo inicial' },
]

/** Origin of the lines (production decision 27). */
export const ORIGIN_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as origens' },
  { value: 'production', label: 'Produção' },
  { value: 'sales', label: 'Vendas' },
]

/** URL word of each origin (the URL stays in Portuguese). */
export const ORIGIN_QUERY: Record<MovementOrigin, string> = { production: 'producao', sales: 'vendas' }

/** The order page, written as text: features do not import each other (Transactions 12 §5). */
export const ORDER_ROUTE_NAME = 'producao-ordem'
/** The posting page, written as text: features do not import each other (Transactions 12 §5). Route of Sales 10. */
export const POSTING_ROUTE_NAME = 'vendas-lancamento'
/** The lot page of Produções, written as text (Transactions 14). */
export const LOT_ROUTE_NAME = 'producao-lote'

/** Lines of a production order never change (production decision 25). */
export const PRODUCTION_NOT_REVERSIBLE =
  'Lançamentos de ordens de produção não podem ser estornados. Corrija o saldo com um Ajuste.'

/** Lines of a sale posting are reversed only with the posting (Transactions 16 D6). */
export const SALE_NOT_REVERSIBLE =
  'Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas.'

export const PERIOD_OPTIONS: { value: PeriodPreset; label: string }[] = [
  { value: 'hoje', label: 'Hoje' },
  { value: '7-dias', label: 'Últimos 7 dias' },
  { value: 'mes', label: 'Este mês' },
  { value: 'personalizado', label: 'Personalizado' },
]

/** Labels of the units the API sends in item.unit (quantity_unit already comes labeled). */
export const UNIT_LABELS: Record<string, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

// --- "Nova Movimentação" (Transactions 06) -----------------------------------------------------

export const REASON_MIN = 3
export const REASON_MAX = 200
export const NOTES_MAX = 1000
export const ITEM_SEARCH_MIN = 2
export const ITEM_SEARCH_SIZE = 10

export const DRAWER_DESCRIPTION = 'Lance entradas, saídas, perdas ou ajustes operacionais de estoque com rastreabilidade total.'
export const DRAWER_NOTICE =
  'Ao confirmar, o saldo é atualizado na hora e o lançamento fica no histórico com data, hora e usuário. Lançamentos não são editados: um erro é corrigido por estorno.'

/** The four cards of the modal (§9.2): value, title, description and tone. */
export const KIND_CARDS: { value: 'purchase' | 'production_use' | 'waste' | 'stock_adjustment'; title: string; description: string; tone: IconTileTone }[] = [
  { value: 'purchase', title: 'Entrada', description: 'Recebimento / Compra', tone: 'success' },
  { value: 'production_use', title: 'Saída', description: 'Consumo / Requisição', tone: 'brand' },
  { value: 'waste', title: 'Perda', description: 'Validade / Descarte', tone: 'brand' },
  { value: 'stock_adjustment', title: 'Ajuste', description: 'Balanço de inventário', tone: 'violet' },
]

/** Description of the "Entrada" card for a semi-prepared item (Inventory 13 §3). */
export const PURCHASE_DISABLED_HINT = 'Insumos semi-preparados não recebem entrada por compra.'

// --- packages of the entry (Transactions 09) -----------------------------------------------------

/** Value of a package in the unit-or-package select: "package:{id}" (D1). */
export const PACKAGE_VALUE_PREFIX = 'package:'
/** After the stock unit of the item, as the Figma ("Padrão do Sistema"). */
export const DEFAULT_UNIT_MARK = ' • Padrão do estoque'
export const NO_ACTIVE_PACKAGES_HINT = 'Sem embalagens ativas. Cadastre no detalhe do insumo.'

/** Units the item takes, by its base unit (decision 22): the same quantity only. */
export const UNITS_BY_BASE: Record<'g' | 'ml' | 'un', { value: Unit; label: string }[]> = {
  g: [
    { value: 'kg', label: 'Quilograma (kg)' },
    { value: 'g', label: 'Grama (g)' },
  ],
  ml: [
    { value: 'l', label: 'Litro (L)' },
    { value: 'ml', label: 'Mililitro (ml)' },
  ],
  un: [{ value: 'un', label: 'Unidade (un)' }],
}

/** Roles shown as the "Responsável" (own labels: no import from features/team, D5). */
export const ROLE_LABELS: Record<string, string> = { admin: 'Administrador', stockist: 'Estoquista', cook: 'Cozinheiro' }
