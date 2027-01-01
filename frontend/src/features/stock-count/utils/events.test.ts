// Tests of utils/events.ts.
import { describe, expect, it } from 'vitest'

import { NOW } from '@/features/stock-count/test-support/fixtures'

import { eventText, timelineEntries } from './events'

describe('eventText', () => {
  const event = (event_type: string, overrides: Record<string, unknown> = {}) => ({
    id: '1a1a1a1a-1a1a-4a1a-8a1a-1a1a1a1a1a1a',
    event_type,
    item: { id: '3e4f5a6b-7c8d-4e9f-8a1b-2c3d4e5f6071', name: 'Vodka Importada 1 L' },
    actor_name: 'Carlos André',
    reason: 'Garrafa quebrada.',
    details: null,
    created_at: '2026-11-24T13:02:00Z',
    ...overrides,
  })

  it('writes the eight types', () => {
    // Stock-Count 12 · case 05
    expect(eventText(event('started', { details: { modality: 'blind' } }), 'Bebidas e Bar')).toEqual({ title: 'Contagem iniciada', detail: 'Bebidas e Bar, modalidade cega.' })
    expect(eventText(event('submitted', { details: { items: 15, excluded: 1 } }), '')).toEqual({ title: 'Contagem enviada', detail: '15 itens, 1 excluído.' })
    expect(eventText(event('assigned', { details: { from: 'Marcos Silva', to: 'Davi Santos' } }), '')).toEqual({ title: 'Responsável alterado', detail: 'De Marcos Silva para Davi Santos.' })
    expect(eventText(event('item_excluded'), '')).toEqual({ title: 'Item excluído', detail: 'Vodka Importada 1 L: "Garrafa quebrada."' })
    expect(eventText(event('recount_requested', { details: { round: 2 } }), '')).toEqual({ title: 'Recontagem pedida', detail: 'Vodka Importada 1 L: "Garrafa quebrada." Rodada 2.' })
    expect(eventText(event('validated', { details: { accepted_moved: 2 } }), '')).toEqual({ title: 'Contagem validada', detail: '2 itens movimentados aceitos.' })
    expect(eventText(event('cancelled'), '')).toEqual({ title: 'Contagem cancelada', detail: 'Garrafa quebrada.' })
    expect(eventText(event('day_cancelled'), '')).toEqual({ title: 'Dia cancelado', detail: 'Garrafa quebrada.' })
  })

  it('names the responsible when the count starts, and who it passed from and to', () => {
    // Stock-Count 14 · case 4
    expect(eventText(event('started', { details: { modality: 'open', responsible: 'Bruna Lima' } }), 'Contagem avulsa').detail).toBe(
      'Contagem avulsa, modalidade aberta. Responsável: Bruna Lima.',
    )
    expect(eventText(event('assigned', { details: { from: 'Bruna Lima', to: 'Davi Santos' } }), '').detail).toBe('De Bruna Lima para Davi Santos.')
  })

  it('writes the events of the write-off and of the reversal', () => {
    // Stock-Count 20 · case 12
    expect(eventText(event('validated', { details: { items: 12, lines: 18, purchases_attested: true } }), '')).toEqual({
      title: 'Contagem validada',
      detail: 'Atestado: todas as compras da janela estão lançadas. 18 linhas gravadas.',
    })
    expect(eventText(event('reversed', { reason: 'Contagem feita no depósito errado.', details: { items: 12, lines: 1 } }), '')).toEqual({
      title: 'Contagem estornada',
      detail: '"Contagem feita no depósito errado.". 1 linha desfeita.',
    })
    expect(eventText(event('surplus_accepted', { reason: 'Sobra conferida.', details: { difference: '2', tolerance: '1', unit: 'un' } }), '').title).toBe(
      'Sobra aceita sem explicação',
    )
    expect(eventText(event('surplus_accepted', { reason: 'Sobra conferida.', details: { difference: '2', tolerance: '1', unit: 'un' } }), '').detail).toContain(
      'Vodka Importada 1 L: "Sobra conferida."',
    )
    const returned = eventText(event('label_returned', { reason: null, details: { lot_code: 'L-0231', label: 'L-0231-03', quantity: '500', unit: 'g' } }), '')
    expect(returned.title).toBe('Etiqueta devolvida pela contagem')
    expect(returned.detail).toContain('L-0231-03, lote L-0231')
  })

  it('marks the first sending as the cut', () => {
    // Stock-Count 20 · case 12 (newest first: the oldest "submitted" is the cut)
    const entries = timelineEntries(
      [event('validated'), event('submitted', { id: 'b' }), event('recount_requested', { details: { round: 2 } }), event('submitted', { id: 'a' })],
      '',
      NOW,
    )
    expect(entries.map((entry) => entry.title)).toEqual(['Contagem validada', 'Contagem enviada', 'Recontagem pedida', 'Contagem enviada (corte)'])
  })

  it('writes the card events and the finalization (Stock-Count 56 · cases 33 and 34)', () => {
    expect(eventText(event('submitted', { details: { card: 'Laticínios', items: 8 } }), '')).toEqual({ title: 'Grupo enviado', detail: 'Laticínios: 8 itens.' })
    expect(eventText(event('submitted', { details: { items: 40, excluded: 2, cards: 3 } }), '')).toEqual({
      title: 'Contagem finalizada',
      detail: '40 itens, 2 excluídos, 3 grupos.',
    })
    expect(eventText(event('assigned', { details: { card: 'Laticínios', from: 'Ana Souza', to: 'Davi Santos' } }), '')).toEqual({
      title: 'Grupo atribuído',
      detail: 'Laticínios: de Ana Souza para Davi Santos.',
    })
  })

  it('takes the finalization as the cut, not the card submissions (Stock-Count 56 · case 35)', () => {
    const card = (id: string) => event('submitted', { id, details: { card: 'Laticínios', items: 8 } })
    const entries = timelineEntries(
      [event('validated'), card('c2'), event('submitted', { id: 'f', details: { items: 16, excluded: 0, cards: 2 } }), card('c1')],
      '',
      NOW,
    )
    expect(entries.map((entry) => entry.title)).toEqual(['Contagem validada', 'Grupo enviado', 'Contagem finalizada (corte)', 'Grupo enviado'])
  })

  it('writes "Evento registrado" for a type it does not know', () => {
    // Stock-Count 12 · case 06
    expect(eventText(event('exported'), '').title).toBe('Evento registrado')
  })
})

describe('the day of sales in the trail (Stock-Count 61 · case 05)', () => {
  const event = (details: Record<string, unknown>) => ({
    id: '2b2b2b2b-2b2b-4b2b-8b2b-2b2b2b2b2b2b',
    event_type: 'sales_day_set',
    item: null,
    actor_name: 'Carlos André',
    reason: null,
    details,
    created_at: '2026-11-24T13:02:00Z',
  })

  it('tells the confirmation and the correction', () => {
    expect(eventText(event({ from: null, to: '2026-11-24', suggested: '2026-11-24' }), '')).toEqual({ title: 'Dia de vendas confirmado', detail: 'Último dia incluído: 24/11/2026.' })
    expect(eventText(event({ from: '2026-11-23', to: '2026-11-24', suggested: null }), '')).toEqual({ title: 'Dia de vendas corrigido', detail: 'De 23/11/2026 para 24/11/2026.' })
  })

  it('is never the cut', () => {
    const submitted = { ...event({ items: 3, excluded: 0 }), id: '3c3c3c3c-3c3c-4c3c-8c3c-3c3c3c3c3c3c', event_type: 'submitted' }
    // Newest first: the correction of the day came after the finalization
    const titles = timelineEntries([event({ from: null, to: '2026-11-24' }), submitted], '', NOW).map((entry) => entry.title)
    expect(titles).toEqual(['Dia de vendas confirmado', 'Contagem enviada (corte)'])
  })
})

describe('a reopened group in the trail (Stock-Count 71 · case 20)', () => {
  it('names the group; who did it is the actor of the line', () => {
    const event = { id: '4d4d4d4d-4d4d-4d4d-8d4d-4d4d4d4d4d4d', event_type: 'card_reopened', item: null, actor_name: 'Carla Lima', reason: null, details: { card: 'Laticínios' }, created_at: '2026-11-24T13:02:00Z' }
    expect(eventText(event, '')).toEqual({ title: 'Grupo reaberto', detail: 'Laticínios.' })
  })
})
