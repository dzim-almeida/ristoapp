// Label and tone of each stock level and the options of the list filters (Inventory 05 §9.3
// and §9.5). Here and not in constants.ts: it imports component types (as Team 04 §4).
import type { BadgeTone, SelectOption } from '@/shared/components'

import { STOCK_LEVEL_LABELS } from '../constants'
import type { StockLevel } from '../types'

// Out of stock and critical share the red of the Figma: the text and the order tell them apart
export const STOCK_LEVEL_TONES: Record<StockLevel, BadgeTone> = {
  out_of_stock: 'danger',
  critical: 'danger',
  low: 'amber',
  ideal: 'success',
  excess: 'info',
}

export const STOCK_LEVELS: StockLevel[] = ['out_of_stock', 'critical', 'low', 'ideal', 'excess']

export const LEVEL_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os níveis' },
  { value: 'below_minimum', label: 'Abaixo do mínimo' },
  ...STOCK_LEVELS.map((level) => ({ value: level, label: STOCK_LEVEL_LABELS[level] })),
]

export const STATUS_OPTIONS: SelectOption[] = [
  { value: 'active', label: 'Ativos' },
  { value: 'inactive', label: 'Inativos' },
  { value: 'all', label: 'Todos' },
]
