// How each financial health reads on screen (Tech-spec 06 §3, decision 18): badge text and
// tone, and the color of the CMV % of the row.
import type { BadgeTone, SelectOption } from '@/shared/components'

import type { Health, HealthFilter } from '../types'

export const HEALTH_LABELS: Record<Health, string> = {
  profitable: 'Lucrativo',
  balanced: 'Equilibrado',
  alert: 'Alerta CMV',
}

// Equilibrado is gray, as its CMV % (review R17): green is only the Lucrativo
export const HEALTH_BADGE_TONES: Record<Health, BadgeTone> = {
  profitable: 'success',
  balanced: 'neutral',
  alert: 'danger',
}

// Green on Lucrativo, gray on Equilibrado, red on Alerta (398:1674, 398:1700, 398:1726). The
// Figma green (#059669) has no token: success-text, the green text of the app (AA at 12 px)
export const HEALTH_CMV_CLASSES: Record<Health, string> = {
  profitable: 'text-success-text',
  balanced: 'text-text-body',
  alert: 'text-danger',
}

/** A dish with some ingredient without cost: no health, no CMV % (review R1). */
export const INCOMPLETE_COST_LABEL = 'Custo incompleto'

export const HEALTH_OPTIONS: (SelectOption & { value: HealthFilter | null })[] = [
  { value: null, label: 'Toda saúde financeira' },
  { value: 'profitable', label: HEALTH_LABELS.profitable },
  { value: 'balanced', label: HEALTH_LABELS.balanced },
  { value: 'alert', label: HEALTH_LABELS.alert },
  { value: 'incomplete', label: INCOMPLETE_COST_LABEL },
]
