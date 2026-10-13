import type { BadgeTone, SelectOption } from '@/shared/components'

import type { MovementsQuery, MovementType, MovementTypeFilter, Period, PeriodPreset } from './types'

/**
 * Query keys start with 'inventory': one invalidation of ['inventory'] after a movement
 * reaches the stock screens and these, without one feature importing the other (D1).
 */
export const movementsKeys = {
  all: ['inventory', 'movements'] as const,
  list: (query: MovementsQuery) => ['inventory', 'movements', 'list', query] as const,
  summary: (period: Period) => ['inventory', 'movements', 'summary', period] as const,
  categoryOptions: ['inventory', 'movements', 'category-options'] as const,
}

export const MOVEMENTS_PAGE_SIZE = 20
export const SEARCH_MAX = 120
export const SEARCH_DEBOUNCE_MS = 300

/** URL word → API type (Transactions 05 §7.2). */
export const TYPE_FILTERS: Record<MovementTypeFilter, MovementType> = {
  entrada: 'purchase',
  saida: 'production_use',
  perda: 'waste',
  ajuste: 'stock_adjustment',
  estorno: 'reversal',
  'saldo-inicial': 'initial_balance',
}

export const TYPE_LABELS: Record<MovementType, string> = {
  purchase: 'Entrada',
  production_use: 'Saída',
  waste: 'Perda',
  stock_adjustment: 'Ajuste',
  reversal: 'Estorno',
  initial_balance: 'Saldo inicial',
}

// The badge has no "info" tone: the adjustment takes violet, as its card in the modal (revision)
export const TYPE_TONES: Record<MovementType, BadgeTone> = {
  purchase: 'success',
  production_use: 'neutral',
  waste: 'danger',
  stock_adjustment: 'violet',
  reversal: 'amber',
  initial_balance: 'brand',
}

export const TYPE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os tipos' },
  { value: 'entrada', label: 'Entrada' },
  { value: 'saida', label: 'Saída' },
  { value: 'perda', label: 'Perda' },
  { value: 'ajuste', label: 'Ajuste' },
  { value: 'estorno', label: 'Estorno' },
  { value: 'saldo-inicial', label: 'Saldo inicial' },
]

export const PERIOD_OPTIONS: { value: PeriodPreset; label: string }[] = [
  { value: 'hoje', label: 'Hoje' },
  { value: '7-dias', label: 'Últimos 7 dias' },
  { value: 'mes', label: 'Este mês' },
  { value: 'personalizado', label: 'Personalizado' },
]

/** Labels of the units the API sends in item.unit (quantity_unit already comes labeled). */
export const UNIT_LABELS: Record<string, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

export const REVERSAL_HELP_TITLE = 'Como realizar um estorno?'
export const REVERSAL_HELP_TEXT =
  'Lançou algo errado? Um administrador pode estornar o lançamento pelo menu da linha. O original continua no histórico e um lançamento contrário corrige o saldo.'
