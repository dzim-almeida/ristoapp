// Label and tone of each stock level and the options of the list filters (Inventory 05 §9.3
// and §9.5). Here and not in constants.ts: it imports component types (as Team 04 §4).
import type { BadgeTone, SelectOption } from '@/shared/components'

import { STOCK_LEVEL_LABELS } from '../constants'
import type { StockLevel } from '../types'

// Critical keeps the light red of the Figma; out of stock, the worst level, is solid red
// (Inventory 07 revision 5, user's decision), so the two no longer look the same
export const STOCK_LEVEL_TONES: Record<StockLevel, BadgeTone> = {
  out_of_stock: 'danger-solid',
  critical: 'danger',
  low: 'amber',
  ideal: 'success',
  excess: 'info',
  pending_limits: 'amber',
}

export const STOCK_LEVELS: StockLevel[] = ['out_of_stock', 'critical', 'low', 'ideal', 'excess']

export const LEVEL_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os níveis' },
  { value: 'below_minimum', label: 'Abaixo do mínimo' },
  { value: 'pending_limits', label: STOCK_LEVEL_LABELS.pending_limits },
  ...STOCK_LEVELS.map((level) => ({ value: level, label: STOCK_LEVEL_LABELS[level] })),
]

// Every status first, as the team and the categories (Inventory 05 revision 3)
export const STATUS_OPTIONS: SelectOption[] = [
  { value: 'all', label: 'Todas as situações' },
  { value: 'active', label: 'Ativos' },
  { value: 'inactive', label: 'Inativos' },
]
