import { describe, expect, it } from 'vitest'

import type { Card } from '../types'
import { canAssignCard, canSubmitCard, cardMissing, cardResponsibleText, cardState, cardSubmittedText, cookCardSubmittedText, firstName, isCardResponsible, pendingCards } from './cards'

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
