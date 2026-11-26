import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import GroupProgressCard from './GroupProgressCard.vue'

const mountCard = (counted: number, excluded: number, canMeasure = true) =>
  mount(GroupProgressCard, { props: { group: { name: 'Bebidas do Salão', total: 6, counted, excluded }, canMeasure } })

describe('GroupProgressCard', () => {
  it('shows pending, partial and complete, and "Ver" once nothing is measured', async () => {
    // Stock-Count 10 · case 23
    expect(mountCard(0, 0).get('[data-part="group-status"]').text()).toBe('Pendente')
    const partial = mountCard(4, 1)
    expect(partial.get('[data-part="group-status"]').text()).toBe('Parcial')
    expect(partial.get('[data-part="group-count"]').text()).toBe('4 de 6 insumos')
    expect(partial.get('[data-part="group-excluded"]').text()).toBe('· 1 excluído')
    expect(mountCard(5, 1).get('[data-part="group-status"]').text()).toBe('Completo')

    expect(partial.get('button').text()).toBe('Continuar')
    const closed = mountCard(6, 0, false)
    expect(closed.get('button').text()).toBe('Ver')
    await closed.get('button').trigger('click')
    expect(closed.emitted('open')).toHaveLength(1)
  })
})
