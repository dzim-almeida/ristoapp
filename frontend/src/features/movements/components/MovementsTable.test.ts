import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { OUTGOING, movement } from '../fixtures'
import type { Movement } from '../types'
import MovementsTable from './MovementsTable.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

function mountTable(movements: Movement[]) {
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(MovementsTable, { movements })) })
  return wrapper.findAll('tbody tr')
}

describe('MovementsTable', () => {
  it('shows a purchase and an outgoing movement with sign, color and values', () => {
    // Transactions 05 · case 09
    const [purchase, outgoing] = mountTable([movement(), OUTGOING])

    expect(purchase!.get('[data-part="code"]').text()).toBe('MV-3F2A9C1B')
    expect(purchase!.text()).toMatch(/13\/10\/2026 \d{2}:\d{2}/)
    expect(purchase!.text()).toContain('Entrada')
    expect(purchase!.get('[data-part="quantity"]').text()).toBe('+15 kg')
    expect(purchase!.get('[data-part="quantity"]').classes()).toContain('text-success-text')
    expect(purchase!.get('[data-part="value"]').text()).toBe('R$ 1.500,00')
    expect(purchase!.get('[data-part="unit-cost"]').text()).toBe('R$ 100,00 / kg')
    expect(outgoing!.get('[data-part="quantity"]').text()).toBe('-10 kg')
    expect(outgoing!.get('[data-part="quantity"]').classes()).toContain('text-danger-text')
    expect(outgoing!.get('[data-part="value"]').text()).toBe('R$ 924,04')
  })

  it('adds "Estornado" to a reversed line', () => {
    // Transactions 05 · case 10
    const [row] = mountTable([movement({ reversed_by: { id: OUTGOING.id, code: 'MV-7A1B2C3D' }, is_reversible: false })])

    expect(row!.text()).toContain('Entrada')
    expect(row!.get('[data-part="reversed"]').text()).toBe('Estornado')
  })

  it('shows "—" without a reason and the whole reason in the title', () => {
    // Transactions 05 · case 11
    const long = 'Requisição da cozinha principal para o turno do jantar de sexta-feira'
    const [empty, full] = mountTable([movement({ reason: null }), movement({ id: OUTGOING.id, reason: long })])

    expect(empty!.get('[data-part="reason"]').text()).toBe('—')
    expect(full!.get('[data-part="reason"]').attributes('title')).toBe(long)
  })
})
