import { describe, expect, it } from 'vitest'

import type { Card } from '../types'
import { canAssignCard, canReopenCard, canSubmitCard, cardMissing, cardOfItem, cardResponsibleText, cardState, cardSubmittedText, cookCardSubmittedText, cardsOfItems, firstName, hasCards, isCardResponsible, nextToMeasure, pendingCards, recountNotice } from './cards'

const ANA = { id: '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d', name: 'Ana Souza' }
const SELF = '99999999-9999-4999-8999-999999999999'
const NOW = new Date('2026-12-21T18:00:00Z') // 15:00 in São Paulo

function card(overrides: Partial<Card> = {}): Card {
  return {
    id: '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80',
    name: 'Laticínios',
    position: 1,
    total: 6,
    counted: 2,
    excluded: 0,
    responsible: ANA,
    submitted_at: null,
    submitted_by_name: null,
    ...overrides,
  }
}

describe('cardState', () => {
  it('reads pending, partial, counted and submitted, the submission winning', () => {
    // Stock-Count 56 · case 38
    expect(cardState(card({ counted: 0 }))).toBe('pending')
    expect(cardState(card({ counted: 2 }))).toBe('partial')
    expect(cardState(card({ counted: 5, excluded: 1 }))).toBe('counted')
    expect(cardState(card({ counted: 2, submitted_at: '2026-12-21T17:32:00Z', submitted_by_name: 'Ana Souza' }))).toBe('submitted')
    expect(cardMissing(card({ counted: 2, excluded: 1 }))).toBe(3)
  })
})

describe('who can do what with a card', () => {
  it('lets the responsible and any admin send it while the count is in progress', () => {
    // Stock-Count 56 · case 39
    const inProgress = { status: 'in_progress' as const }
    const mine = card({ responsible: { id: SELF, name: 'Rafael Souza' } })
    expect(canSubmitCard(mine, inProgress, SELF, false)).toBe(true)
    expect(canSubmitCard(card(), inProgress, SELF, true)).toBe(true)
    expect(canSubmitCard(card(), inProgress, SELF, false)).toBe(false)
    expect(canSubmitCard({ ...mine, submitted_at: '2026-12-21T17:32:00Z' }, inProgress, SELF, true)).toBe(false)
    expect(canSubmitCard(mine, { status: 'draft' }, SELF, true)).toBe(false)
    expect(isCardResponsible(card({ responsible: null }), SELF)).toBe(false)
    expect(isCardResponsible(mine, undefined)).toBe(false)
  })

  it('lets only the admin assign a card that is not submitted, while the count is open', () => {
    // Stock-Count 56 · case 40
    expect(canAssignCard(card(), { status: 'draft' }, true)).toBe(true)
    expect(canAssignCard(card(), { status: 'in_progress' }, true)).toBe(true)
    expect(canAssignCard(card({ submitted_at: '2026-12-21T17:32:00Z' }), { status: 'in_progress' }, true)).toBe(false)
    expect(canAssignCard(card(), { status: 'in_progress' }, false)).toBe(false)
    expect(canAssignCard(card(), { status: 'completed' }, true)).toBe(false)
  })
})

describe('card texts', () => {
  it('says who sent the card and when, with the day when it was not today', () => {
    // Stock-Count 56 · case 41
    expect(cardSubmittedText(card({ submitted_at: '2026-12-21T17:32:00Z', submitted_by_name: 'Ana Souza' }), NOW)).toBe('Enviado por Ana Souza às 14:32')
    expect(cardSubmittedText(card({ submitted_at: '2026-12-19T17:32:00Z', submitted_by_name: 'Ana Souza' }), NOW)).toBe('Enviado por Ana Souza em 19/12 às 14:32')
    expect(cardSubmittedText(card({ submitted_at: '2026-12-21T17:32:00Z', submitted_by_name: null }), NOW)).toBe('Enviado às 14:32')
    expect(cardSubmittedText(card(), NOW)).toBeNull()
  })

  it('says "Enviado por você" to the cook who sent it, and the name when the admin did (Stock-Count 57 · cases 22 and 23)', () => {
    const mine = { submitted_at: '2026-12-21T17:32:00Z', submitted_by_name: 'Rafael Souza' }
    expect(cookCardSubmittedText(mine, 'Rafael Souza', NOW)).toBe('Enviado por você às 14:32')
    expect(cookCardSubmittedText({ ...mine, submitted_at: '2026-12-19T17:32:00Z' }, 'Rafael Souza', NOW)).toBe('Enviado por você em 19/12 às 14:32')
    expect(cookCardSubmittedText({ ...mine, submitted_by_name: 'Carla Lima' }, 'Rafael Souza', NOW)).toBe('Enviado por Carla Lima às 14:32')
    expect(cookCardSubmittedText({ submitted_at: null, submitted_by_name: null }, 'Rafael Souza', NOW)).toBeNull()
  })

  it('names the responsible, or says an old card has none', () => {
    expect(cardResponsibleText(card())).toBe('Responsável: Ana Souza')
    expect(cardResponsibleText(card({ responsible: null }))).toBe('Sem responsável gravado')
    expect(firstName('Ana Maria Souza')).toBe('Ana')
  })

  it('lists the cards not submitted in the frozen order', () => {
    const cards = [card({ id: 'b', position: 2 }), card({ id: 'c', position: 3, submitted_at: '2026-12-21T17:32:00Z' }), card({ id: 'a', position: 1 })]
    expect(pendingCards(cards).map((entry) => entry.id)).toEqual(['a', 'b'])
  })
})

describe('cards in the review (Stock-Count 58)', () => {
  const LATICINIOS = card({ id: '11111111-1111-4111-8111-111111111111', name: 'Laticínios', position: 2 })
  const HORTIFRUTI = card({ id: '22222222-2222-4222-8222-222222222222', name: 'Hortifruti', position: 1 })

  it('says whether the count was divided by responsible; an old count has none (decision 201)', () => {
    expect(hasCards({ groups: [LATICINIOS, HORTIFRUTI] })).toBe(true)
    expect(hasCards({ groups: [card({ responsible: null })] })).toBe(false)
    expect(hasCards({ groups: [] })).toBe(false)
  })

  it('takes the card of an item from its lowest frozen position; no group, no card', () => {
    // Stock-Count 58 · case 15
    const cards = [LATICINIOS, HORTIFRUTI]
    expect(cardOfItem({ groups: [{ id: LATICINIOS.id, name: 'Laticínios' }, { id: HORTIFRUTI.id, name: 'Hortifruti' }] }, cards)).toEqual(HORTIFRUTI)
    expect(cardOfItem({ groups: [{ id: LATICINIOS.id, name: 'Laticínios' }] }, cards)).toEqual(LATICINIOS)
    expect(cardOfItem({ groups: [{ id: '33333333-3333-4333-8333-333333333333', name: 'Outro' }] }, cards)).toBeNull()
    expect(cardOfItem({ groups: [] }, cards)).toBeNull()
  })

  it('lists the cards of some items once each, in the frozen order', () => {
    const inLaticinios = { groups: [{ id: LATICINIOS.id, name: 'Laticínios' }] }
    const inHortifruti = { groups: [{ id: HORTIFRUTI.id, name: 'Hortifruti' }] }
    expect(cardsOfItems([inLaticinios, inLaticinios, inHortifruti, { groups: [] }], [LATICINIOS, HORTIFRUTI])).toEqual([HORTIFRUTI, LATICINIOS])
    expect(cardsOfItems([], [LATICINIOS])).toEqual([])
  })

  it('says which cards went back to the responsible, by name', () => {
    // Stock-Count 58 · cases 11 and 12
    expect(recountNotice(['Laticínios', 'Hortifruti'], 'Ana Souza')).toBe('Os grupos Laticínios e Hortifruti voltaram para Ana Souza.')
    expect(recountNotice(['Laticínios', 'Hortifruti'], null)).toBe('Os grupos Laticínios e Hortifruti voltaram para os responsáveis.')
    expect(recountNotice(['Laticínios'], 'Ana Souza')).toBe('O grupo Laticínios voltou para Ana Souza.')
    expect(recountNotice(['Laticínios'], null)).toBe('O grupo Laticínios voltou para o responsável.')
    expect(recountNotice(['A', 'B', 'C'], null)).toBe('Os grupos A, B e C voltaram para os responsáveis.')
  })

  it('keeps the text of a count without cards', () => {
    expect(recountNotice([], 'Ana Souza')).toBe('A contagem voltou para Ana Souza.')
  })
})

describe('canReopenCard (Stock-Count 71 · case 16)', () => {
  const sent = card({ responsible: ANA, submitted_at: '2026-12-21T17:32:00Z', submitted_by_name: 'Ana Souza' })

  it('lets the responsible and the admin take a sent card back only while the count is in progress', () => {
    expect(canReopenCard(sent, { status: 'in_progress' }, ANA.id, false)).toBe(true)
    expect(canReopenCard(sent, { status: 'in_progress' }, SELF, true)).toBe(true)
    expect(canReopenCard(sent, { status: 'in_progress' }, SELF, false)).toBe(false)
    expect(canReopenCard(sent, { status: 'awaiting_validation' }, ANA.id, true)).toBe(false)
    expect(canReopenCard(card({ responsible: ANA }), { status: 'in_progress' }, ANA.id, true)).toBe(false)
  })
})

describe('nextToMeasure', () => {
  it('goes around the list, over the cards sent or with nothing left to count', () => {
    // Stock-Count 70 · case 13
    const group = (id: string, position: number, counted = 0, submitted_at: string | null = null) => ({ id, position, total: 2, counted, excluded: 0, submitted_at })
    const list = [group('c', 3), group('a', 1), group('b', 2, 2), group('d', 4, 0, '2026-12-21T17:32:00Z')]

    expect(nextToMeasure(list, 'a')?.id).toBe('c')
    expect(nextToMeasure(list, 'c')?.id).toBe('a')
    expect(nextToMeasure([group('a', 1), group('b', 2, 2)], 'a')).toBeNull()
  })
})
