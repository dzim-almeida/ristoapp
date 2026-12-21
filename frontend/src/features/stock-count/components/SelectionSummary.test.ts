import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { SELECTION_PREVIEW } from '../test-support/fixtures'
import SelectionSummary from './SelectionSummary.vue'

const EMPTY = { item_count: 0, skipped_inactive: 0, groups: [], too_large: false, closing: false }

describe('SelectionSummary', () => {
  it('shows the items, the cards, the totals by card and the notes of a partial count', () => {
    // Stock-Count 55 · case 23
    const wrapper = mount(SelectionSummary, { props: { preview: SELECTION_PREVIEW, scope: 'item_groups' } })

    expect(wrapper.get('[data-part="count"]').text()).toBe('38')
    expect(wrapper.text()).toContain('insumos')
    expect(wrapper.text()).not.toContain('insumos únicos')
    expect(wrapper.get('[data-part="card-count"]').text()).toBe('3 cartões')
    expect(wrapper.findAll('[data-part="by-group"] li').map((row) => row.text())).toEqual([
      'Insumos Secos e Grãos18 insumos',
      'Bebidas do Salão15 insumos',
      'Carnes e Aves8 insumos',
    ])
    expect(wrapper.findAll('[data-part="notes"] li').map((row) => row.text())).toEqual([
      '2 insumos inativos ficam de fora.',
      'Limite de 1.000 insumos por contagem.',
    ])
  })

  it('says the selection closes the cycle, and names the chosen groups that became no card', () => {
    // Stock-Count 55 · case 24 and the amber note (decision 198)
    const chosen = [...SELECTION_PREVIEW.groups.map((group) => ({ id: group.id, name: group.name })), { id: 'f0e1d2c3-b4a5-4968-87f6-e5d4c3b2a190', name: 'Embalagens' }]
    const wrapper = mount(SelectionSummary, { props: { preview: { ...SELECTION_PREVIEW, closing: true }, scope: 'item_groups', chosenGroups: chosen } })

    const notes = wrapper.findAll('[data-part="notes"] li').map((row) => row.text())
    expect(notes).toContain('Esta seleção cobre todos os insumos do CMV: a contagem vai fechar o ciclo.')
    expect(notes).toContain('Sem insumo para contar, fica de fora: Embalagens.')
    // The complete count closes the cycle by itself: no note
    const all = mount(SelectionSummary, { props: { preview: { ...SELECTION_PREVIEW, closing: true }, scope: 'all' } })
    expect(all.text()).not.toContain('vai fechar o ciclo')
  })

  it('counts the CMV items of the complete count, and explains an empty one', () => {
    // Stock-Count 37 · case 09
    const wrapper = mount(SelectionSummary, { props: { preview: { ...EMPTY, item_count: 42 }, scope: 'all' } })
    expect(wrapper.get('[data-part="count"]').text()).toBe('42')
    expect(wrapper.text()).toContain('insumos do CMV')

    const empty = mount(SelectionSummary, { props: { preview: EMPTY, scope: 'all' } })
    expect(empty.get('[data-part="problem"]').text()).toBe('Os grupos que contam no CMV não têm insumos ativos, nem inativos com saldo.')
  })

  it('warns about an empty and a too large selection', () => {
    // Stock-Count 55 · case 25
    const empty = mount(SelectionSummary, { props: { preview: EMPTY, scope: 'items' } })
    expect(empty.get('[data-part="count"]').text()).toBe('0')
    expect(empty.get('[data-part="problem"]').text()).toBe('Nenhum insumo para contar na seleção. Escolha outro grupo ou insumo.')

    const large = mount(SelectionSummary, { props: { preview: { ...EMPTY, item_count: 1240, too_large: true }, scope: 'all' } })
    expect(large.get('[data-part="count"]').text()).toBe('1.240')
    expect(large.get('[data-part="problem"]').text()).toBe('A seleção passa de 1.000 insumos. Divida em mais de uma contagem.')
  })
})
