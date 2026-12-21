// The cards of a count (Stock-Count 56 §6.1): state, who may do what, and the texts of the card.
import type { Card, CardState, CookCard, Execution } from '@/features/stock-count/types'
import { formatDate, localDay, localToday } from './days'
import { instantTime } from './executions'
import { groupStatus } from './measurement'

/** Pending, partial or counted by the progress; submitted wins (decision 194). */
export function cardState(card: Pick<Card, 'total' | 'counted' | 'excluded' | 'submitted_at'>): CardState {
  if (card.submitted_at !== null) return 'submitted'
  const status = groupStatus(card)
  return status === 'complete' ? 'counted' : status
}

export const cardMissing = (card: Pick<Card, 'total' | 'counted' | 'excluded'>): number => Math.max(card.total - card.counted - card.excluded, 0)

/** Who measures the card: only its responsible, the admin included (decision 189). */
export const isCardResponsible = (card: Pick<Card, 'responsible'>, userId: string | undefined): boolean =>
  userId !== undefined && card.responsible?.id === userId

/** Who sends it: the responsible, or any admin (decision 196). Only while the count is in progress. */
export function canSubmitCard(
  card: Pick<Card, 'responsible' | 'submitted_at'>,
  execution: Pick<Execution, 'status'>,
  userId: string | undefined,
  isAdmin: boolean,
): boolean {
  return execution.status === 'in_progress' && card.submitted_at === null && (isAdmin || isCardResponsible(card, userId))
}

/** The admin reassigns any card not submitted, while the count is open (Stock-Count 51 §4.2). */
export function canAssignCard(card: Pick<Card, 'submitted_at'>, execution: Pick<Execution, 'status'>, isAdmin: boolean): boolean {
  return isAdmin && card.submitted_at === null && ['draft', 'in_progress', 'awaiting_validation'].includes(execution.status)
}

/** "Enviado por Ana Souza às 14:32" (decision 192); with the day when it was not today. */
export function cardSubmittedText(card: Pick<Card, 'submitted_at' | 'submitted_by_name'>, now: Date): string | null {
  if (card.submitted_at === null) return null
  const time = instantTime(card.submitted_at)
  const sentOn = localDay(new Date(card.submitted_at))
  const when = sentOn === localToday(now) ? `às ${time}` : `em ${formatDate(card.submitted_at).slice(0, 5)} às ${time}`
  return card.submitted_by_name ? `Enviado por ${card.submitted_by_name} ${when}` : `Enviado ${when}`
}

/** "Responsável: Ana Souza", or "Sem responsável gravado" on an old card (decision 201). */
export const cardResponsibleText = (card: Pick<Card, 'responsible'>): string =>
  card.responsible ? `Responsável: ${card.responsible.name}` : 'Sem responsável gravado'

/** The cards not submitted, in the frozen order: the finalization waits for them (decision 193). */
export const pendingCards = (cards: Card[]): Card[] => [...cards].sort((a, b) => a.position - b.position).filter((card) => card.submitted_at === null)

/** The first word of a name: "Enviar no lugar de Ana". */
export const firstName = (name: string): string => name.trim().split(/\s+/)[0] ?? name

/**
 * "Enviado por você às 14:32" (decision 192): the cook reads his own submission; when the admin sent it in his place
 * (decision 196) the name comes as it is. Same day rule as `cardSubmittedText`.
 */
export function cookCardSubmittedText(card: Pick<CookCard, 'submitted_at' | 'submitted_by_name'>, selfName: string | undefined, now: Date): string | null {
  const text = cardSubmittedText(card, now)
  if (text === null || card.submitted_by_name === null || card.submitted_by_name !== selfName) return text
  return text.replace(`Enviado por ${card.submitted_by_name}`, 'Enviado por você')
}
