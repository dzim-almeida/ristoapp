// How each financial health reads on screen (Tech-spec 06 §3, decision 18): badge text and
// tone, and the color of the CMV % of the row.
import type { BadgeTone, SelectOption } from '@/shared/components'

import type { Health } from '../types'

export const HEALTH_LABELS: Record<Health, string> = {
  profitable: 'Lucrativo',
  balanced: 'Equilibrado',
  alert: 'Alerta CMV',
}

// Both healthy ones green, as the Figma (398:1676, 398:1702)
export const HEALTH_BADGE_TONES: Record<Health, BadgeTone> = {
  profitable: 'success',
  balanced: 'success',
  alert: 'danger',
}

// Green on Lucrativo, gray on Equilibrado, red on Alerta (398:1674, 398:1700, 398:1726). The
// Figma green (#059669) has no token: success-text, the green text of the app (AA at 12 px)
export const HEALTH_CMV_CLASSES: Record<Health, string> = {
  profitable: 'text-success-text',
  balanced: 'text-text-body',
  alert: 'text-danger',
}

export const HEALTH_OPTIONS: SelectOption[] = [
  { value: null, label: 'Toda saúde financeira' },
  { value: 'profitable', label: HEALTH_LABELS.profitable },
  { value: 'balanced', label: HEALTH_LABELS.balanced },
  { value: 'alert', label: HEALTH_LABELS.alert },
]
