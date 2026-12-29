import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import type { Card } from '../types'
import CardsSummary from './CardsSummary.vue'

const ANA = { id: '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d', name: 'Ana Souza' }
const BRUNO = { id: '2c3d4e5f-6071-4b8c-9d0e-1f2a3b4c5d6e', name: 'Bruno Lima' }
const NOW = new Date('2026-12-21T18:00:00Z') // 15:00 in São Paulo

const LATICINIOS: Card = {
  id: '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80',
  name: 'Laticínios',
  position: 1,
  total: 6,
  counted: 6,
  excluded: 0,
  responsible: ANA,
  submitted_at: '2026-12-21T17:32:00Z',
  submitted_by_name: 'Ana Souza',
}
const HORTIFRUTI: Card = {
  id: '5f607182-93a4-4e1f-8a3b-4c5d6e7f8091',
  name: 'Hortifruti',
  position: 2,
  total: 8,
  counted: 7,
  excluded: 1,
  responsible: BRUNO,
  submitted_at: '2026-12-21T17:50:00Z',
  submitted_by_name: 'Carla Lima',
}

let wrapper: VueWrapper | undefined
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

function mountSummary(cards: Card[], activeCardId: string | null = null) {
  wrapper = mount(CardsSummary, { props: { cards, now: NOW, activeCardId } })
  return wrapper
}

describe('CardsSummary', () => {
  it('shows each card with its responsible and who sent it, even the admin in the place of the responsible', () => {
    // Stock-Count 58 · case 01
    const summary = mountSummary([HORTIFRUTI, LATICINIOS])
    expect(summary.get('h2').text()).toBe('Cartões')
    expect(summary.text()).toContain('A validação vale para a contagem inteira.')
    const rows = summary.findAll('[data-part="summary-card"]')
    // The frozen order, not the order of the props
    expect(rows.map((row) => row.get('[data-part="summary-name"]').text())).toEqual(['Laticínios', 'Hortifruti'])
    expect(rows[0]!.text()).toContain('Responsável: Ana Souza')
    expect(rows[0]!.text()).toContain('Enviado por Ana Souza às 14:32')
    expect(rows[0]!.text()).toContain('6 de 6 insumos')
    expect(rows[1]!.text()).toContain('Responsável: Bruno Lima')
    expect(rows[1]!.text()).toContain('Enviado por Carla Lima às 14:50')
    expect(rows[1]!.text()).toContain('7 de 8 insumos')
  })

  it('says "Não enviado" for a card that went back to recount', () => {
    // Stock-Count 58 · case 02
    const summary = mountSummary([LATICINIOS, { ...HORTIFRUTI, submitted_at: null, submitted_by_name: null }])
    const rows = summary.findAll('[data-part="summary-card"]')
    expect(rows[0]!.text()).not.toContain('Não enviado')
    expect(rows[1]!.text()).toContain('Não enviado')
    expect(rows[1]!.text()).not.toContain('Enviado por')
  })

  it('filters by the card clicked and clears the filter on the second click', async () => {
    // Stock-Count 58 · case 03
    const summary = mountSummary([LATICINIOS, HORTIFRUTI])
    const [first] = summary.findAll('[data-part="summary-card"]')
    expect(first!.attributes('aria-pressed')).toBe('false')
    await first!.trigger('click')
    expect(summary.emitted('select')).toEqual([[LATICINIOS.id]])

    await summary.setProps({ activeCardId: LATICINIOS.id })
    expect(summary.findAll('[data-part="summary-card"]')[0]!.attributes('aria-pressed')).toBe('true')
    expect(summary.findAll('[data-part="summary-card"]')[1]!.attributes('aria-pressed')).toBe('false')
    await summary.findAll('[data-part="summary-card"]')[0]!.trigger('click')
    expect(summary.emitted('select')?.[1]).toEqual([null])
  })

  it('names a card with no responsible recorded', () => {
    const summary = mountSummary([{ ...LATICINIOS, responsible: null }])
    expect(summary.text()).toContain('Sem responsável gravado')
  })
})
