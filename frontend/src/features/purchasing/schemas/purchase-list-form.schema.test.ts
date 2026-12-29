import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { purchaseListItem } from '../purchase.fixtures'
import type { PurchaseListFormValues } from '../types'
import { purchaseListFormSchema } from './purchase-list-form.schema'

const VALID: PurchaseListFormValues = {
  name: 'Hortifrúti da semana',
  description: '',
  status: 'active',
  frequency: 'weekly',
  weekdays: [1, 3],
  monthDay: null,
  startsOn: '2026-12-21',
  startsOnChanged: false,
  items: [purchaseListItem()],
}

const issues = (values: PurchaseListFormValues): Record<string, string> => {
  const result = purchaseListFormSchema.safeParse(values)
  const found: Record<string, string> = {}
  if (!result.success) for (const issue of result.error.issues) found[issue.path.join('.')] ??= issue.message
  return found
}

beforeEach(() => {
  vi.useFakeTimers()
  vi.setSystemTime(new Date('2026-12-19T15:00:00Z'))
})
afterEach(() => vi.useRealTimers())

describe('purchaseListFormSchema (Purchasing 16 §7.1)', () => {
  it.each(['A', 'a'.repeat(121)])('refuses a name of %s characters with the name message', (name) => {
    // case 9
    expect(issues({ ...VALID, name }).name).toBe('Informe o nome da lista, com 2 a 120 caracteres.')
  })

  it('refuses a description of 501 characters', () => {
    // case 9
    expect(issues({ ...VALID, description: 'a'.repeat(501) }).description).toBe('Use no máximo 500 caracteres.')
    expect(issues({ ...VALID, description: 'a'.repeat(500) }).description).toBeUndefined()
  })

  it('asks for the weekdays of a weekly list and the day of a monthly one', () => {
    // case 10
    expect(issues({ ...VALID, weekdays: [] }).weekdays).toBe('Escolha ao menos um dia da semana.')
    expect(issues({ ...VALID, frequency: 'monthly', weekdays: [], monthDay: null }).monthDay).toBe('Escolha o dia do mês.')
  })

  it('refuses an unreal date, a changed date before today, and accepts an old date that was not changed', () => {
    // case 11
    expect(issues({ ...VALID, startsOn: null }).startsOn).toBe('Informe a data no formato dd/mm/aaaa.')
    expect(issues({ ...VALID, startsOn: '2026-12-18', startsOnChanged: true }).startsOn).toBe('A data de início não pode ser anterior a hoje.')
    expect(issues({ ...VALID, startsOn: '2026-12-18', startsOnChanged: false }).startsOn).toBeUndefined()
    expect(issues({ ...VALID, startsOn: '2026-12-19', startsOnChanged: true }).startsOn).toBeUndefined()
  })

  it('asks for at least one item and refuses 101', () => {
    // case 12
    expect(issues({ ...VALID, items: [] }).items).toBe('Inclua ao menos um insumo.')
    const many = Array.from({ length: 101 }, (_, index) => purchaseListItem({ id: crypto.randomUUID(), position: index }))
    expect(issues({ ...VALID, items: many }).items).toBe('Limite de 100 insumos por lista.')
  })

  it.each([
    ['daily', { frequency: 'daily', weekdays: [] }],
    ['weekly', { frequency: 'weekly', weekdays: [6] }],
    ['biweekly', { frequency: 'biweekly', weekdays: [] }],
    ['monthly', { frequency: 'monthly', weekdays: [], monthDay: 31 }],
  ])('accepts valid values of a %s list', (_name, fields) => {
    // case 13
    expect(purchaseListFormSchema.safeParse({ ...VALID, ...fields }).success).toBe(true)
  })
})
