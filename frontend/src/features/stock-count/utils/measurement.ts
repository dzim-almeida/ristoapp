// Measurement (Stock-Count 10): the total in the display unit, group and item badges, relative times.
import type { MeasurementRowValues } from '@/features/stock-count/schemas/measurement-form.schema'
import type {
  ExecutionItem,
  GroupProgress,
  GroupStatus,
  ItemBadge,
  ItemPackage,
} from '@/features/stock-count/types'
import { addDecimal, multiplyDecimal } from '@/shared/utils/decimal'
import { UNIT_FACTORS } from '@/features/stock-count/constants'
import { formatDay, localDay, timeFormat } from './days'

/**
 * The total of the rows in the display unit (D7), as the backend: each row to the base with 4
 * places (to_base), the sum to the display unit with 3 (to_display). null while a row is blank.
 */
export function toDisplayTotal(rows: MeasurementRowValues[], item: { unit: ExecutionItem['item']['unit']; packages: ItemPackage[] }): string | null {
  let base = '0'
  for (const row of rows) {
    if (row.quantity === null || row.quantity === '') return null
    const factor = row.packageId ? item.packages.find((pack) => pack.id === row.packageId)?.factor : row.unit ? UNIT_FACTORS[row.unit] : undefined
    if (factor === undefined) return null
    base = addDecimal(base, multiplyDecimal(row.quantity, factor, 4), 4)
  }
  // The display factors are 1 or 1000: dividing is multiplying by 0.001
  return multiplyDecimal(base, UNIT_FACTORS[item.unit] === '1' ? '1' : '0.001', 3)
}

/** The badge of a group: by counted plus excluded against the total (§9.1). */
export function groupStatus(group: Pick<GroupProgress, 'total' | 'counted' | 'excluded'>): GroupStatus {
  const done = group.counted + group.excluded
  if (done === 0) return 'pending'
  return done >= group.total ? 'complete' : 'partial'
}

/** Every item of the group is counted or excluded; a group with no items has nothing left to count. */
export function groupDone(group: Pick<GroupProgress, 'total' | 'counted' | 'excluded'>): boolean {
  return group.counted + group.excluded >= group.total
}

/** The group that follows `groupId` in the order of the list (by position); null at the last one or when it is not in the list. */
export function groupAfter<T extends Pick<GroupProgress, 'id' | 'position'>>(groups: T[], groupId: string): T | null {
  const ordered = [...groups].sort((a, b) => a.position - b.position)
  const index = ordered.findIndex((group) => group.id === groupId)
  return index === -1 ? null : (ordered[index + 1] ?? null)
}

/** The badge of an item: excluded, pending, zero (total 0) or counted. */
export function itemBadge(item: Pick<ExecutionItem, 'status' | 'total'>): ItemBadge {
  if (item.status === 'excluded') return 'excluded'
  if (item.status === 'pending') return 'pending'
  // A semi-prepared item counted by its labels (or "Não há etiquetas") has no total of parts (F1)
  if (item.total === null) return 'counted'
  return Number(item.total) === 0 ? 'zero' : 'counted'
}

/** "Hoje, 07:32" or "Ter 24/11, 07:32", an instant in São Paulo. */
export function startedText(instant: string, now: Date): string {
  const date = new Date(instant)
  const day = formatDay(localDay(date), now)
  return `${day}, ${timeFormat.format(date)}`
}

/** "há 2 horas", "há 5 minutos", "agora", "há 3 dias". */
export function relativeText(instant: string, now: Date): string {
  const minutes = Math.max(Math.floor((now.getTime() - new Date(instant).getTime()) / 60000), 0)
  if (minutes < 1) return 'agora'
  if (minutes < 60) return `há ${minutes} ${minutes === 1 ? 'minuto' : 'minutos'}`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `há ${hours} ${hours === 1 ? 'hora' : 'horas'}`
  const days = Math.floor(hours / 24)
  return `há ${days} ${days === 1 ? 'dia' : 'dias'}`
}
