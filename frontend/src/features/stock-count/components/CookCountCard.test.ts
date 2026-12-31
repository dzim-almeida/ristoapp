import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseBadge, BaseProgress } from '@/shared/components'

import { cookCard, cookExecutionEntry } from '../test-support/fixtures'
import CookCountCard from './CookCountCard.vue'

const NOW = new Date('2026-11-24T18:00:00Z') // 15:00 in São Paulo
const mountCard = (entry = cookExecutionEntry()) => mount(CookCountCard, { props: { execution: entry, selfName: 'Rafael Souza', now: NOW } })

describe('CookCountCard', () => {
  it('shows the title, the code, the situation and a row per card, with "Abrir" on the open ones', async () => {
    // Stock-Count 57 · §8.2
    const wrapper = mountCard(cookExecutionEntry({ cards: [cookCard(), cookCard({ id: 'c2', name: 'Descartáveis', position: 3, total: 4, counted: 0 })] }))

    expect(wrapper.get('h2').text()).toBe('Câmara fria — sexta')
    expect(wrapper.get('[data-part="code"]').text()).toBe('CT-0031')
    expect(wrapper.get('[data-part="count-status"]').text()).toBe('Em andamento')
    const rows = wrapper.findAll('[data-part="cook-card-row"]')
    expect(rows).toHaveLength(2)
    expect(rows[0]!.text()).toContain('Bebidas do Salão')
    expect(rows[0]!.text()).toContain('2 de 6 insumos')
    expect(rows[0]!.text()).toContain('Abrir')
    await rows[1]!.trigger('click')
    expect(wrapper.emitted('open')).toEqual([['c2']])
  })

  it('marks a sent card, still openable, and a count sent to the admin', () => {
    const wrapper = mountCard(
      cookExecutionEntry({
        status: 'awaiting_validation',
        cards: [cookCard({ counted: 6, submitted_at: '2026-11-24T17:32:00Z', submitted_by_name: 'Rafael Souza' })],
      }),
    )

    expect(wrapper.get('[data-part="count-status"]').text()).toBe('Enviada ao administrador')
    const row = wrapper.get('[data-part="cook-card-row"]')
    expect(row.text()).toContain('Enviado')
    expect(row.text()).not.toContain('Abrir')
    expect(wrapper.get('[data-part="card-submitted"]').text()).toBe('Enviado por você às 14:32')
  })

  it('shows a sent card in green and leaves an open one as it was (Stock-Count 57, Revisão 4)', () => {
    const wrapper = mountCard(cookExecutionEntry({ cards: [cookCard({ counted: 6, submitted_at: '2026-11-24T17:32:00Z' }), cookCard({ id: 'c2', position: 3 })] }))

    const rows = wrapper.findAll('[data-part="cook-card-row"]')
    const [sent, open] = [rows[0]!, rows[1]!]
    expect(sent.getComponent(BaseBadge).props('tone')).toBe('success')
    expect(sent.getComponent(BaseProgress).props('tone')).toBe('success')
    expect(sent.get('[data-part="card-submitted"]').classes()).toContain('text-success-text')
    expect(open.getComponent(BaseProgress).props('tone')).toBe('brand')
  })
})
