import { type ChartColor, GROUP_COLORS } from '../constants'
import type { GroupRef } from '../types'

/** The color of a group is its own: it does not change with the period nor with its place in a list. */
export function groupColor({ kind, color_position: position }: GroupRef): ChartColor {
  if (kind === 'preparations') return GROUP_COLORS.preparations
  return (position && GROUP_COLORS.positions[position - 1]) || GROUP_COLORS.removed
}

/** "Embalagens (excluído)" for a group that is not in use anymore. */
export function groupName({ kind, name }: GroupRef): string {
  return kind === 'removed' ? `${name} (excluído)` : name
}
