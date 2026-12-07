import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import GroupProgressCard from './GroupProgressCard.vue'

const mountCard = (counted: number, excluded: number, labels: { labels: number; pots: number } | null = null) =>
  mount(GroupProgressCard, { props: { group: { name: 'Bebidas do Salão', total: 6, counted, excluded }, labels } })

describe('GroupProgressCard', () => {
  it('shows "CONTADA" when complete and "FALTAM n" otherwise, with no button: the card opens the category (case 07c)', async () => {
    // Stock-Count 32 §16 · case 07c; frame E02n
    expect(mountCard(0, 0).get('[data-part="group-status"]').text()).toBe('FALTAM 6')
    const partial = mountCard(4, 1)
    expect(partial.get('[data-part="group-status"]').text()).toBe('FALTAM 1')
    expect(partial.get('[data-part="group-count"]').text()).toContain('4 de 6 insumos')
    expect(mountCard(5, 1).get('[data-part="group-status"]').text()).toBe('CONTADA')
    expect(partial.find('button').exists()).toBe(true)
    expect(partial.findAll('button')).toHaveLength(1)
    expect(partial.text()).not.toContain('Continuar')
    expect(partial.text()).not.toContain('Revisar')
    await partial.get('button').trigger('click')
    expect(partial.emitted('open')).toHaveLength(1)
  })

  it('shows the labels of the category as a line, with no "Revisar" on a complete category', () => {
    // Stock-Count 19 · case 18; frame E02n: "sem etiquetas" / "28 etiquetas lidas"
    expect(mountCard(6, 0, { labels: 0, pots: 0 }).get('[data-part="group-labels"]').text()).toBe('sem etiquetas')
    expect(mountCard(6, 0, { labels: 28, pots: 0 }).get('[data-part="group-labels"]').text()).toBe('28 etiquetas lidas')
    expect(mountCard(6, 0, { labels: 28, pots: 0 }).text()).not.toContain('Revisar')
  })

  it('marks the next category to measure with the red border (Figma 1880)', () => {
    const plain = mount(GroupProgressCard, { props: { group: { name: 'A', total: 6, counted: 1, excluded: 0 } } })
    const next = mount(GroupProgressCard, { props: { group: { name: 'A', total: 6, counted: 1, excluded: 0 }, highlighted: true } })
    expect(plain.get('button').classes()).not.toContain('border-primary')
    expect(next.get('button').classes()).toContain('border-primary')
  })
})
