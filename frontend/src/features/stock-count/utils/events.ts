// The trail of the result (Stock-Count 12 and 20): the text of each event and the timeline.
import type { ExecutionEvent, TimelineEntry } from '@/features/stock-count/types'
import { dayDate } from './cmv'
import { localDay, localToday, timeFormat } from './days'
import { quantityText } from './review'

const detailNumber = (details: ExecutionEvent['details'], key: string): number => Number(details?.[key] ?? 0)
const detailText = (details: ExecutionEvent['details'], key: string): string => String(details?.[key] ?? '')
const itemName = (event: ExecutionEvent): string => event.item?.name ?? detailText(event.details, 'name')

/** The title and the detail of an event (§9.4); an unknown type is "Evento registrado" (D5). */
export function eventText(event: ExecutionEvent, origin: string): { title: string; detail: string } {
  const details = event.details
  switch (event.event_type) {
    case 'started': {
      // The responsible from Stock-Count 14 on: older events have no such key
      const responsible = detailText(details, 'responsible')
      const modality = detailText(details, 'modality') === 'open' ? 'aberta' : 'cega'
      return { title: 'Contagem iniciada', detail: `${origin}, modalidade ${modality}.${responsible ? ` Responsável: ${responsible}.` : ''}` }
    }
    case 'submitted': {
      const items = detailNumber(details, 'items')
      const excluded = detailNumber(details, 'excluded')
      // Stock-Count 56 §8.9: the card submission names the card; the finalization counts the cards
      if (details && 'card' in details) return { title: 'Grupo enviado', detail: `${detailText(details, 'card')}: ${items} ${items === 1 ? 'item' : 'itens'}.` }
      if (details && 'cards' in details) {
        const cards = detailNumber(details, 'cards')
        return {
          title: 'Contagem finalizada',
          detail: `${items} ${items === 1 ? 'item' : 'itens'}, ${excluded} ${excluded === 1 ? 'excluído' : 'excluídos'}, ${cards} ${cards === 1 ? 'grupo' : 'grupos'}.`,
        }
      }
      return { title: 'Contagem enviada', detail: `${items} ${items === 1 ? 'item' : 'itens'}, ${excluded} ${excluded === 1 ? 'excluído' : 'excluídos'}.` }
    }
    case 'assigned':
      if (details && 'card' in details) return { title: 'Grupo atribuído', detail: `${detailText(details, 'card')}: de ${detailText(details, 'from')} para ${detailText(details, 'to')}.` }
      return { title: 'Responsável alterado', detail: `De ${detailText(details, 'from')} para ${detailText(details, 'to')}.` }
    case 'card_reopened':
      return { title: 'Grupo reaberto', detail: `${detailText(details, 'card')}.` }
    case 'sales_day_set': {
      const to = dayDate(detailText(details, 'to'))
      const from = detailText(details, 'from')
      if (from) return { title: 'Dia de vendas corrigido', detail: `De ${dayDate(from)} para ${to}.` }
      return { title: 'Dia de vendas confirmado', detail: `Último dia incluído: ${to}.` }
    }
    case 'item_excluded':
      return { title: 'Item excluído', detail: `${itemName(event)}: "${event.reason ?? ''}"` }
    case 'recount_requested':
      return { title: 'Recontagem pedida', detail: `${itemName(event)}: "${event.reason ?? ''}" Rodada ${detailNumber(details, 'round')}.` }
    case 'validated': {
      // Before Stock-Count 16 the validation wrote nothing: the old events keep their text
      if (details && 'lines' in details) {
        const lines = detailNumber(details, 'lines')
        return { title: 'Contagem validada', detail: `Atestado: todas as compras da janela estão lançadas. ${lines} ${lines === 1 ? 'linha gravada' : 'linhas gravadas'}.` }
      }
      const accepted = detailNumber(details, 'accepted_moved')
      return { title: 'Contagem validada', detail: `${accepted} ${accepted === 1 ? 'item movimentado aceito' : 'itens movimentados aceitos'}.` }
    }
    case 'reversed': {
      const lines = detailNumber(details, 'lines')
      return { title: 'Contagem estornada', detail: `"${event.reason ?? ''}". ${lines} ${lines === 1 ? 'linha desfeita' : 'linhas desfeitas'}.` }
    }
    case 'surplus_accepted':
      return {
        title: 'Sobra aceita sem explicação',
        detail: `${itemName(event)}: "${event.reason ?? ''}" Sobra de ${quantityText(detailText(details, 'difference'), detailText(details, 'unit') || null)}.`,
      }
    case 'label_returned':
      return {
        title: 'Etiqueta devolvida pela contagem',
        detail: `${itemName(event)}: ${detailText(details, 'label')}, lote ${detailText(details, 'lot_code')} (${quantityText(detailText(details, 'quantity') || '0', detailText(details, 'unit') || null)}).`,
      }
    case 'cancelled':
      return { title: 'Contagem cancelada', detail: event.reason ?? '' }
    case 'day_cancelled':
      return { title: 'Dia cancelado', detail: event.reason ?? '' }
    default:
      return { title: 'Evento registrado', detail: event.reason ?? '' }
  }
}

const cutTitle = (text: { title: string; detail: string }, isCut: boolean) => (isCut ? { ...text, title: `${text.title} (corte)` } : text)

/** The lines of the trail: the time of today ("10:02"), with the day otherwise ("23/11 10:02"). */
export function timelineEntries(events: ExecutionEvent[], origin: string, now: Date): TimelineEntry[] {
  const today = localToday(now)
  // Newest first: the last "submitted" of the list that is no card submission is the cut (Stock-Count 20 §9.4;
  // the card submission is no cut, decision 204)
  const cut = events.map((event) => (event.event_type === 'submitted' && !(event.details && 'card' in event.details) ? 'cut' : '')).lastIndexOf('cut')
  return events.map((event, index) => {
    const instant = new Date(event.created_at)
    const day = localDay(instant)
    const time = timeFormat.format(instant)
    return {
      id: event.id,
      time: day === today ? time : `${day.slice(8, 10)}/${day.slice(5, 7)} ${time}`,
      ...cutTitle(eventText(event, origin), index === cut),
      actor: event.actor_name,
    }
  })
}
