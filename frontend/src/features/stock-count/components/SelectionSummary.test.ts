import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { SELECTION_PREVIEW } from '../test-support/fixtures'
import SelectionSummary from './SelectionSummary.vue'

describe('SelectionSummary', () => {
  it('shows the unique items, the totals by group and the notes', () => {
    // Stock-Count 09 · case 33
    const wrapper = mount(SelectionSummary, { props: { preview: SELECTION_PREVIEW, scope: 'groups' } })

    expect(wrapper.get('[data-part="count"]').text()).toBe('38')
    expect(wrapper.text()).toContain('insumos únicos')
    expect(wrapper.findAll('[data-part="by-group"] li').map((row) => row.text())).toEqual([
      'Insumos Secos e Grãos18 insumos',
      'Bebidas do Salão15 insumos',
      'Carnes e Aves8 insumos',
    ])
    expect(wrapper.findAll('[data-part="notes"] li').map((row) => row.text())).toEqual([
      '3 insumos aparecem em mais de um grupo e entram uma vez.',
      '2 insumos inativos ficam de fora.',
      'Limite de 1.000 insumos por contagem.',
    ])
  })

  it('counts the CMV items of the complete count, and explains an empty one', () => {
    // Stock-Count 37 · case 09
    const wrapper = mount(SelectionSummary, { props: { preview: { item_count: 42, skipped_inactive: 0, groups: [], too_large: false }, scope: 'all' } })
    expect(wrapper.get('[data-part="count"]').text()).toBe('42')
    expect(wrapper.text()).toContain('insumos do CMV')
    expect(wrapper.text()).not.toContain('insumos únicos')

    const empty = mount(SelectionSummary, { props: { preview: { item_count: 0, skipped_inactive: 0, groups: [], too_large: false }, scope: 'all' } })
    expect(empty.get('[data-part="problem"]').text()).toBe('Os grupos que contam no CMV não têm insumos ativos, nem inativos com saldo.')
  })

  it('warns about an empty and a too large selection', () => {
    // Stock-Count 09 · case 34
    const empty = mount(SelectionSummary, { props: { preview: { item_count: 0, skipped_inactive: 0, groups: [], too_large: false }, scope: 'items' } })
    expect(empty.get('[data-part="count"]').text()).toBe('0')
    expect(empty.get('[data-part="problem"]').text()).toBe('Nenhum insumo ativo na seleção. Escolha outro grupo, categoria ou item.')

    const large = mount(SelectionSummary, { props: { preview: { item_count: 1240, skipped_inactive: 0, groups: [], too_large: true }, scope: 'all' } })
    expect(large.get('[data-part="count"]').text()).toBe('1.240')
    expect(large.get('[data-part="problem"]').text()).toBe('A seleção passa de 1.000 insumos. Divida em mais de uma contagem.')
  })
})
