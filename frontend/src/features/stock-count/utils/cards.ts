// The cards of a count (Stock-Count 56 §6.1): state, who may do what, and the texts of the card.
import type { Card, CardState, CookCard, Execution, ResultItem } from '@/features/stock-count/types'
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

/** Who takes a submitted card back: the same as who sends it, while the count is not finalized (Stock-Count 71). */
export function canReopenCard(
  card: Pick<Card, 'responsible' | 'submitted_at'>,
  execution: Pick<Execution, 'status'>,
  userId: string | undefined,
  isAdmin: boolean,
): boolean {
  return execution.status === 'in_progress' && card.submitted_at !== null && (isAdmin || isCardResponsible(card, userId))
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

/** The count was divided by responsible (Stock-Count 49 on): at least one card has one. Old counts: none (decision 201). */
export const hasCards = (execution: Pick<Execution, 'groups'>): boolean => execution.groups.some((card) => card.responsible !== null)

/** The card of a result item: its first frozen group, the lowest position (Stock-Count 50 D4). Null: no card. */
export function cardOfItem<T extends Pick<Card, 'id' | 'position'>>(item: Pick<ResultItem, 'groups'>, cards: T[]): T | null {
  const own = cards.filter((card) => item.groups.some((group) => group.id === card.id))
  return own.length === 0 ? null : own.reduce((first, card) => (card.position < first.position ? card : first))
}

/** The cards that the items belong to, in the frozen order and without repeating (the notice after a recount). */
export function cardsOfItems<T extends Pick<Card, 'id' | 'position'>>(items: Pick<ResultItem, 'groups'>[], cards: T[]): T[] {
  const found = new Set(items.map((item) => cardOfItem(item, cards)).filter((card): card is T => card !== null))
  return [...found].sort((a, b) => a.position - b.position)
}

/** "A, B e C": the names in the order they come. */
const joinNames = (names: string[]): string => (names.length <= 1 ? (names[0] ?? '') : `${names.slice(0, -1).join(', ')} e ${names[names.length - 1]}`)

/**
 * The notice after a recount (decision 195): "Os grupos Laticínios e Hortifruti voltaram para Ana Souza." or, keeping
 * each one's responsible, "... voltaram para os responsáveis." One card: "O grupo Laticínios voltou para ...". No card
 * (an old count): "A contagem voltou para {nome}." (the text of before the cards).
 */
export function recountNotice(cardNames: string[], responsibleName: string | null): string {
  const names = [...new Set(cardNames)]
  if (names.length === 0) return `A contagem voltou para ${responsibleName ?? 'o responsável'}.`
  if (names.length === 1) return `O grupo ${names[0]} voltou para ${responsibleName ?? 'o responsável'}.`
  return `Os grupos ${joinNames(names)} voltaram para ${responsibleName ?? 'os responsáveis'}.`
}

/**
 * "Próximo grupo" of the measure mode (Stock-Count 70 §6.4): the next one in the frozen order, around the list, that
 * the person measures, was not sent and still has something to count. Null: there is none.
 */
export function nextToMeasure<T extends Pick<Card, 'id' | 'position' | 'total' | 'counted' | 'excluded' | 'submitted_at'>>(cards: T[], currentId: string): T | null {
  const ordered = [...cards].sort((a, b) => a.position - b.position)
  const at = ordered.findIndex((card) => card.id === currentId)
  const around = [...ordered.slice(at + 1), ...ordered.slice(0, Math.max(at, 0))]
  return around.find((card) => card.submitted_at === null && cardMissing(card) > 0) ?? null
}
