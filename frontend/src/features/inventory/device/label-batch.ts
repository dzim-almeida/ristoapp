// The list of the device label reading (Operational 10 §12.1 and §12.2): pure functions that turn
// it into the operations of the batch, say what it does and find the line a refusal points at.
import type { ApiError } from '@/shared/api/errors'

import type { LabelInfo, LabelOperation, LabelUse } from '../types'
import { formatQuantity } from '../utils'

/** At most this many operations go in one batch (Operational 09). */
export const LABEL_BATCH_MAX = 50

/** A line of "Lidas agora": nothing of it is written before the PIN. */
export type DraftEntry =
  | { key: string; kind: 'use'; info: LabelInfo; quantity: string | null; leftover: string | null; correctsUseId: string | null }
  | { key: string; kind: 'return'; info: LabelInfo; use: LabelUse; quantity: string | null }
  /** A leftover of an older reading, already saved. */
  | { key: string; kind: 'leftover'; info: LabelInfo; use: LabelUse; quantity: string }
  | { key: string; kind: 'refused'; title: string | null; text: string; label: string }

export interface BatchOperations {
  operations: LabelOperation[]
  /** The line of each operation: the leftover of a reading points at the reading's line. */
  keys: string[]
}

/** The list as the batch takes it (§12.2, D3); the refused lines stay out. */
export function toOperations(entries: readonly DraftEntry[]): BatchOperations {
  const operations: LabelOperation[] = []
  const keys: string[] = []
  const push = (operation: LabelOperation, key: string) => {
    operations.push(operation)
    keys.push(key)
  }
  for (const entry of entries) {
    if (entry.kind === 'use') {
      const index = operations.length
      push(
        {
          kind: 'use',
          lot_id: entry.info.lot.id,
          portion_number: entry.info.portion_number,
          ...(entry.quantity ? { quantity: entry.quantity } : {}),
          ...(entry.correctsUseId ? { corrects_use_id: entry.correctsUseId } : {}),
        },
        entry.key,
      )
      if (entry.leftover) push({ kind: 'leftover', use_index: index, quantity: entry.leftover }, entry.key)
    } else if (entry.kind === 'return') {
      push({ kind: 'return', use_id: entry.use.id, ...(entry.quantity ? { quantity: entry.quantity } : {}) }, entry.key)
    } else if (entry.kind === 'leftover') {
      push({ kind: 'leftover', use_id: entry.use.id, quantity: entry.quantity }, entry.key)
    }
  }
  return { operations, keys }
}

/** Readings and returns: what "Continuar · {n} etiquetas" counts (§11.2). */
export function labelCount(entries: readonly DraftEntry[]): number {
  return entries.filter((entry) => entry.kind === 'use' || entry.kind === 'return').length
}

interface Leftover {
  quantity: string
  unit: LabelInfo['item']['unit']
}

function leftovers(entries: readonly DraftEntry[]): Leftover[] {
  const found: Leftover[] = []
  for (const entry of entries) {
    if (entry.kind === 'use' && entry.leftover) found.push({ quantity: entry.leftover, unit: entry.info.item.unit })
    if (entry.kind === 'leftover') found.push({ quantity: entry.quantity, unit: entry.use.unit })
  }
  return found
}

const plural = (count: number, one: string, many: string) => (count === 1 ? one : many)

/**
 * "2 etiquetas saem do estoque e 1 volta. Sobra de 300 g para etiquetar." (A10), or, after the
 * write, "2 etiquetas saíram do estoque e 1 voltou. A sobra de 300 g voltou ao lote." (A12).
 */
export function batchSummary(entries: readonly DraftEntry[], tense: 'present' | 'past'): string {
  const out = entries.filter((entry) => entry.kind === 'use').length
  const back = entries.filter((entry) => entry.kind === 'return').length
  const past = tense === 'past'
  const parts: string[] = []
  if (out > 0) {
    const verb = past ? plural(out, 'saiu', 'saíram') : plural(out, 'sai', 'saem')
    parts.push(`${out} ${plural(out, 'etiqueta', 'etiquetas')} ${verb} do estoque`)
  }
  if (back > 0) {
    const verb = past ? plural(back, 'voltou', 'voltaram') : plural(back, 'volta', 'voltam')
    parts.push(out > 0 ? `${back} ${verb}` : `${back} ${plural(back, 'etiqueta', 'etiquetas')} ${verb} ao estoque`)
  }
  const sentences = parts.length > 0 ? [`${parts.join(' e ')}.`] : []
  const left = leftovers(entries)
  if (left.length === 1) {
    const quantity = formatQuantity(left[0]!.quantity, left[0]!.unit)
    sentences.push(past ? `A sobra de ${quantity} voltou ao lote.` : `Sobra de ${quantity} para etiquetar.`)
  } else if (left.length > 1) {
    sentences.push(past ? `${left.length} sobras voltaram ao lote.` : `${left.length} sobras para etiquetar.`)
  }
  return sentences.join(' ')
}

/** The operation a refusal of the batch points at: details[0].field = "operations.<i>" (§7). */
export function refusalIndex(error: ApiError): number | null {
  const field = error.details[0]?.field ?? ''
  const match = /^operations\.(\d+)(?:\.|$)/.exec(field)
  return match ? Number(match[1]) : null
}

/** "{item} · Porção 3 de 10" or "{item} · Lote inteiro" (A03). */
export function entryLabel(info: LabelInfo): string {
  return `${info.item.name} · ${info.portioning === 'whole' ? 'Lote inteiro' : info.portion_label}`
}
