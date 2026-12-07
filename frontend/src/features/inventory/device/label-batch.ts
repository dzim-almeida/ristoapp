// The list of the device label reading (Operational 10 §12.1 and §12.2; Operational 13 §10.3): pure
// functions that turn it into the operations of the batch, say what it does and find the line a
// refusal points at. The list only has readings: a reading is a total take, with no quantity, no
// leftover and no return (decision 151).
import type { ApiError } from '@/shared/api/errors'

import type { LabelInfo, LabelOperation } from '../types'

/** At most this many operations go in one batch (Operational 09). */
export const LABEL_BATCH_MAX = 50

/** A line of "Lidas agora": nothing of it is written before the PIN. */
export type DraftEntry =
  | { key: string; kind: 'use'; info: LabelInfo; correctsUseId: string | null }
  | { key: string; kind: 'refused'; title: string | null; text: string; label: string }

export interface BatchOperations {
  operations: LabelOperation[]
  /** The line of each operation, in the order of the batch. */
  keys: string[]
}

/** The list as the batch takes it (§12.2, D3); the refused lines stay out. */
export function toOperations(entries: readonly DraftEntry[]): BatchOperations {
  const operations: LabelOperation[] = []
  const keys: string[] = []
  for (const entry of entries) {
    if (entry.kind !== 'use') continue
    operations.push({
      kind: 'use',
      lot_id: entry.info.lot.id,
      portion_number: entry.info.portion_number,
      ...(entry.correctsUseId ? { corrects_use_id: entry.correctsUseId } : {}),
    })
    keys.push(entry.key)
  }
  return { operations, keys }
}

/** Readings: what "Continuar · {n} etiquetas" counts (§11.2). */
export function labelCount(entries: readonly DraftEntry[]): number {
  return entries.filter((entry) => entry.kind === 'use').length
}

/**
 * "2 etiquetas saem do estoque." (A10), or, after the write, "2 etiquetas saíram do estoque." (A12).
 */
export function batchSummary(entries: readonly DraftEntry[], tense: 'present' | 'past'): string {
  const out = labelCount(entries)
  if (out === 0) return ''
  const past = tense === 'past'
  const label = out === 1 ? 'etiqueta' : 'etiquetas'
  const verb = past ? (out === 1 ? 'saiu' : 'saíram') : out === 1 ? 'sai' : 'saem'
  return `${out} ${label} ${verb} do estoque.`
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

/** The badge of a reading of the list: "Pote baixado" or "Porção baixada" (Operational 13 §10.3). */
export function readingText(info: LabelInfo): string {
  return info.portioning === 'whole' ? 'Pote baixado' : 'Porção baixada'
}
