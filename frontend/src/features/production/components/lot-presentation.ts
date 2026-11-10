// Label, tone and icon of the lot and portion statuses (Production 08 §9), shared by the list, the
// detail and the overview.
import { Check, CircleMinus, CircleX, Clock } from '@lucide/vue'
import type { Component } from 'vue'

import type { BadgeTone, SelectOption } from '@/shared/components'

import type { LotStatus, PortionStatus } from '../types'

export const LOT_STATUS_PRESENTATION: Record<LotStatus, { label: string; tone: BadgeTone; icon: Component; text: string }> = {
  valid: { label: 'Válido', tone: 'success', icon: Check, text: 'text-text-body' },
  expiring: { label: 'Vence em breve', tone: 'amber', icon: Clock, text: 'text-amber' },
  expired: { label: 'Vencido', tone: 'danger', icon: CircleX, text: 'text-danger' },
  depleted: { label: 'Esgotado', tone: 'neutral', icon: CircleMinus, text: 'text-text-muted' },
}

/** Color of the balance bar by status (frame 533-2). */
export const LOT_BAR: Record<LotStatus, string> = {
  valid: 'bg-success',
  expiring: 'bg-amber',
  expired: 'bg-danger',
  depleted: 'bg-text-muted',
}

/** The dot before the item name, as the order list. */
export const LOT_DOT: Record<LotStatus, string> = {
  valid: 'bg-success',
  expiring: 'bg-amber',
  expired: 'bg-danger',
  depleted: 'bg-text-muted',
}

export const PORTION_STATUS_PRESENTATION: Record<PortionStatus, { label: string; tone: BadgeTone }> = {
  stored: { label: 'Guardada', tone: 'success' },
  separated: { label: 'Separada', tone: 'info' },
  used: { label: 'Usada', tone: 'neutral' },
  replaced: { label: 'Substituída', tone: 'neutral' },
  label_pending: { label: 'Etiqueta pendente', tone: 'amber' },
}

export const LOT_STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as situações' },
  { value: 'valid', label: 'Válidos' },
  { value: 'expiring', label: 'Vencem em breve' },
  { value: 'expired', label: 'Vencidos' },
  { value: 'depleted', label: 'Esgotados' },
]
