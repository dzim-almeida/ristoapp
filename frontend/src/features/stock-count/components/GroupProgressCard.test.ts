import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseBadge, BaseProgress } from '@/shared/components'

import { CARLA, DAVI } from '../test-support/fixtures'
import GroupProgressCard from './GroupProgressCard.vue'

type Extra = Record<string, unknown>
const base = { name: 'Bebidas do Salão', total: 6, counted: 0, excluded: 0, responsible: CARLA, submitted_at: null, submitted_by_name: null }
const mountCard = (card: Extra = {}, props: Extra = {}) => mount(GroupProgressCard, { props: { card: { ...base, ...card }, now: new Date('2026-12-21T15:00:00'), ...props } })

describe('GroupProgressCard', () => {
  it('shows "CONTADO" when complete and "FALTAM n" otherwise; the card opens the measurement', async () => {
    // Stock-Count 56 · case 20; frame E02n
    expect(mountCard().get('[data-part="group-status"]').text()).toBe('FALTAM 6')
    const partial = mountCard({ counted: 4, excluded: 1 })
    expect(partial.get('[data-part="group-status"]').text()).toBe('FALTAM 1')
    expect(partial.get('[data-part="group-count"]').text()).toContain('4 de 6 insumos')
    expect(mountCard({ counted: 5, excluded: 1 }).get('[data-part="group-status"]').text()).toBe('CONTADO')
    await partial.get('[data-part="card-open"]').trigger('click')
    expect(partial.emitted('open')).toHaveLength(1)
  })

  it('shows the responsible, the "Seu grupo" badge and the sent line, with ENVIADO', () => {
    // Stock-Count 56 · case 21
    const mine = mountCard({}, { mine: true })
    expect(mine.get('[data-part="card-responsible"]').text()).toContain('Responsável: Carla Lima')
    expect(mine.get('[data-part="card-mine"]').text()).toBe('Seu grupo')
    expect(mountCard().find('[data-part="card-mine"]').exists()).toBe(false)

    const sent = mountCard({ counted: 6, submitted_at: '2026-12-21T14:32:00', submitted_by_name: 'Carla Lima' })
    expect(sent.get('[data-part="group-status"]').text()).toBe('ENVIADO')
    expect(sent.get('[data-part="card-submitted"]').text()).toContain('Enviado por Carla Lima')

    expect(mountCard({ responsible: null }).get('[data-part="card-responsible"]').text()).toBe('Sem responsável gravado')
  })

  it('turns the badge, the bar and the sent line green once the card is sent (Stock-Count 56, Revisão 3)', () => {
    const sent = mountCard({ counted: 6, submitted_at: '2026-12-21T14:32:00', submitted_by_name: 'Carla Lima' })
    expect(sent.getComponent(BaseBadge).props('tone')).toBe('success')
    expect(sent.getComponent(BaseProgress).props('tone')).toBe('success')
    expect(sent.get('[data-part="card-submitted"]').classes()).toContain('text-success-text')

    expect(mountCard({ counted: 6 }).getComponent(BaseProgress).props('tone')).toBe('brand')
    expect(mountCard().getComponent(BaseBadge).props('tone')).toBe('amber')
  })

  it('offers "Enviar grupo" or "Enviar no lugar de {nome}" and "Atribuir" outside the opening button', async () => {
    // Stock-Count 56 · case 22
    const own = mountCard({ counted: 6 }, { mine: true, canSubmit: true })
    expect(own.get('[data-part="card-actions"]').text()).toContain('Enviar grupo')
    await own.get('[data-part="card-actions"] button').trigger('click')
    expect(own.emitted('submit')).toHaveLength(1)

    const foreign = mountCard({ responsible: DAVI }, { canSubmit: true, canAssign: true })
    expect(foreign.get('[data-part="card-actions"]').text()).toContain('Enviar no lugar de Davi')
    await foreign.findAll('[data-part="card-actions"] button')[1]!.trigger('click')
    expect(foreign.emitted('assign')).toHaveLength(1)

    expect(mountCard().find('[data-part="card-actions"]').exists()).toBe(false)
    // The action is never inside the opening button
    expect(own.get('[data-part="card-open"]').find('button').exists()).toBe(false)
  })

  it('shows the labels of the card as a line', () => {
    // Stock-Count 19 · case 18; frame E02n: "sem etiquetas" / "28 etiquetas lidas"
    expect(mountCard({}, { labels: { labels: 0, pots: 0 } }).get('[data-part="group-labels"]').text()).toBe('sem etiquetas')
    expect(mountCard({}, { labels: { labels: 28, pots: 0 } }).get('[data-part="group-labels"]').text()).toBe('28 etiquetas lidas')
  })

  it('marks the next card to measure with the red border (Figma 1880)', () => {
    // Stock-Count 56 · case 23
    expect(mountCard().get('article').classes()).not.toContain('border-primary')
    expect(mountCard({}, { highlighted: true }).get('article').classes()).toContain('border-primary')
  })

  it('the single card of a count without cards has no responsible, no badge and no actions', () => {
    // Stock-Count 56 · case 24
    const plain = mount(GroupProgressCard, { props: { card: { name: 'Insumos da contagem', total: 6, counted: 2, excluded: 0 }, plain: true, canSubmit: true } })
    expect(plain.find('[data-part="card-responsible"]').exists()).toBe(false)
    expect(plain.find('[data-part="card-actions"]').exists()).toBe(false)
    expect(plain.get('[data-part="group-status"]').text()).toBe('FALTAM 4')
  })

  it('offers "Reabrir grupo" on a sent card to who may take it back (Stock-Count 71 · case 16)', async () => {
    const sent = mountCard({ submitted_at: '2026-12-21T12:00:00Z', submitted_by_name: 'Carla Lima' }, { canReopen: true })
    expect(sent.get('[data-part="card-actions"]').text()).toBe('Reabrir grupo')
    await sent.get('[data-part="card-actions"] button').trigger('click')
    expect(sent.emitted('reopen')).toHaveLength(1)
  })
})
