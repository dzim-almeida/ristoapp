// Texts, stages and destinations of the executions in the lists, and the accuracy band
// (Stock-Count 07, 14 and 32).
import type { Role } from '@/features/auth/types'
import type { AccuracyBand, ExecutionListEntry } from '@/features/stock-count/types'
import { EXECUTION_ROUTE_NAME, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME } from '@/features/stock-count/constants'
import { formatDay, localDay, timeFormat } from './days'

/** The title of a count on every screen: the name, else the code (ADR-004 §2.5; the server builds it). */
export const executionTitle = (execution: Pick<ExecutionListEntry, 'display_name'>): string => execution.display_name

/**
 * The origin of a count without a name (opened before Stock-Count 49, decision 201): the routine
 * it came from, or "Contagem avulsa" / "Contagem corretiva". A named count has none.
 */
export function executionOriginNote(execution: ExecutionListEntry): string | null {
  if (execution.name !== null) return null
  if (execution.routine) return `Rotina ${execution.routine.name}`
  return execution.origin === 'correction' ? 'Contagem corretiva' : 'Contagem avulsa'
}

/** SELECTION_EMPTY of a complete count (moved from utils/routines.ts). */
export const ALL_ITEMS_EMPTY_MESSAGE = 'Os grupos que contam no CMV não têm insumos ativos, nem inativos com saldo.'

/** The notes of the second line, in the order of the frame "2 · Visão Geral — Execuções". */
export function executionNotes(execution: ExecutionListEntry): string[] {
  const notes: string[] = []
  if (execution.modality === 'open') notes.push('Contagem aberta')
  if (execution.moved_count > 0) {
    notes.push(`${execution.moved_count} ${execution.moved_count === 1 ? 'item movimentado' : 'itens movimentados'}`)
  }
  if (execution.corrects) notes.push(`Corrige ${execution.corrects.code}`)
  if (execution.corrected_by) notes.push(`Corrigida por ${execution.corrected_by.code}`)
  return notes
}

const STAGES: Record<ExecutionListEntry['status'], string> = {
  draft: 'Criada',
  in_progress: 'Iniciada',
  awaiting_validation: 'Enviada',
  completed: 'Concluída',
  cancelled: 'Cancelada',
}

/** The line under the date: the last step the execution went through. */
export function executionStage(execution: ExecutionListEntry): string {
  return execution.day_cancelled ? 'Dia cancelado' : STAGES[execution.status]
}

/** The instant of the stage, read in the column "Data". */
function stageInstant(execution: ExecutionListEntry): string {
  return (
    execution.cancelled_at ?? execution.validated_at ?? execution.submitted_at ?? execution.started_at ?? execution.created_at
  )
}

/** "Hoje · 07:32" for today, otherwise the day ("Ter 17/11"); a cancelled day shows that day. */
export function executionDate(execution: ExecutionListEntry, now: Date): string {
  if (execution.day_cancelled && execution.scheduled_for) return formatDay(execution.scheduled_for, now)
  const instant = new Date(stageInstant(execution))
  const day = formatDay(localDay(instant), now)
  return day === 'Hoje' ? `Hoje · ${timeFormat.format(instant)}` : day
}

/**
 * The screen a row opens (§9.5): the progress while counting (or cancelled), the review for the admin
 * once submitted, the result otherwise. A cancelled day has nothing to show.
 */
export function executionDestination(
  execution: ExecutionListEntry,
  role: Role | null,
): { name: string; params: { executionId: string } } | null {
  if (execution.day_cancelled) return null
  const params = { executionId: execution.id }
  switch (execution.status) {
    case 'awaiting_validation':
      return { name: role === 'admin' ? REVIEW_ROUTE_NAME : RESULT_ROUTE_NAME, params }
    case 'completed':
      return { name: RESULT_ROUTE_NAME, params }
    default:
      return { name: EXECUTION_ROUTE_NAME, params }
  }
}

/** The time of an instant in São Paulo, "15:30". */
export const instantTime = (instant: string): string => timeFormat.format(new Date(instant))

/** The second line of the date in the history (frame 8): "Concluída às 15:30", or the stage alone. */
export function historyStage(execution: ExecutionListEntry, now: Date): string {
  const stage = executionStage(execution)
  if (execution.day_cancelled) return stage
  // "Hoje · 07:32" already carries the time
  if (executionDate(execution, now).startsWith('Hoje')) return stage
  return `${stage} às ${instantTime(stageInstant(execution))}`
}

/** "15 de 15", "14 de 15 · 1 excluído"; nothing for a cancelled one. */
export function historyItems(execution: ExecutionListEntry): string {
  if (execution.status === 'cancelled') return '—'
  const { counted, total, excluded } = execution.progress
  return excluded > 0 ? `${counted} de ${total} · ${excluded} ${excluded === 1 ? 'excluído' : 'excluídos'}` : `${counted} de ${total}`
}

const percentFormat = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })

/** "93%", "93,3%"; "—" before the submission. */
/** The band of an accuracy for its color (Stock-Count 14 §6.4): ≥ 98, ≥ 95, ≥ 90 and below; none without a value. */
export function accuracyBand(accuracy: string | null): AccuracyBand | null {
  if (accuracy === null) return null
  const value = Number(accuracy)
  return value >= 98 ? 'good' : value >= 95 ? 'attention' : value >= 90 ? 'low' : 'critical'
}

export const accuracyText = (accuracy: string | null): string => (accuracy === null ? '—' : `${percentFormat.format(Number(accuracy))}%`)
/**
 * The kind of a count, as the list says it (Stock-Count 32 §10.1): the closing that closes the cycle,
 * the partial that does not, and the late count of a closing (dated at its cut, decision 145).
 */
export function executionKindChip(execution: Pick<ExecutionListEntry, 'kind' | 'closing'>): { label: string; tone: 'success' | 'neutral' } {
  if (execution.kind === 'closing') return { label: 'Fecha o ciclo', tone: 'success' }
  if (execution.kind === 'late') return { label: `Tardia de ${execution.closing?.code ?? ''}`.trim(), tone: 'neutral' }
  return { label: 'Parcial · não fecha', tone: 'neutral' }
}
