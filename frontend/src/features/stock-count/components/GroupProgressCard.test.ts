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

describe('GroupProgressCard after Stock-Count 19', () => {
  it('shows the labels of the group and "Revisar" on a complete group', () => {
    // Stock-Count 19 · case 17
    const labels = (count: number, pots: number) =>
      mount(GroupProgressCard, { props: { group: { name: 'Molhos', total: 6, counted: 6, excluded: 0 }, canMeasure: true, labels: { labels: count, pots } } })
    expect(labels(0, 0).get('[data-part="group-labels"]').text()).toBe('sem etiquetas')
    expect(labels(28, 0).get('[data-part="group-labels"]').text()).toBe('28 etiquetas lidas')
    const pots = labels(13, 3)
    expect(pots.get('[data-part="group-labels"]').text()).toBe('13 etiquetas · 3 potes')
    expect(pots.get('button').text()).toBe('Revisar')
    expect(mountCard(4, 0).find('[data-part="group-labels"]').exists()).toBe(false)
  })
})
