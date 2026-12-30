// Label, tone and icon of each status and badge of an order (decision 30), shared by the list and
// the detail.
import { Check, CircleX, Clock, Flame, TrendingDown } from '@lucide/vue'
import type { Component } from 'vue'

import type { BadgeTone } from '@/shared/components'

import type { OrderStatus } from '../types'

export const ORDER_STATUS_PRESENTATION: Record<OrderStatus, { label: string; tone: BadgeTone; icon: Component }> = {
  pending: { label: 'Pendente', tone: 'amber', icon: Clock },
  completed: { label: 'Concluída', tone: 'success', icon: Check },
  cancelled: { label: 'Cancelada', tone: 'neutral', icon: CircleX },
}

/** "Com perda" (decision 16) and "Rendimento baixo" (decision 14). */
export const LOSS_BADGE = { label: 'Com perda', tone: 'danger', icon: Flame } as const
export const LOW_YIELD_BADGE = { label: 'Rendimento baixo', tone: 'amber', icon: TrendingDown } as const

/** The colored dot before the recipe name, as the Figma (D4): the cancelled order is gray. */
export const ORDER_STATUS_DOT: Record<OrderStatus, string> = {
  pending: 'bg-amber',
  completed: 'bg-success',
  cancelled: 'bg-text-muted',
}

export const STATUS_OPTIONS = [
  { value: null, label: 'Todas as situações' },
  { value: 'pending', label: 'Pendentes' },
  { value: 'completed', label: 'Concluídas' },
  { value: 'cancelled', label: 'Canceladas' },
]
