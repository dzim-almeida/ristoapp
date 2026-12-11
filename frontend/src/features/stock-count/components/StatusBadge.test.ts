import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseBadge } from '@/shared/components'

import StatusBadge from './StatusBadge.vue'

describe('StatusBadge', () => {
  it.each([
    ['scheduled', 'Programada', 'neutral'],
    ['in_progress', 'Em andamento', 'brand'],
    ['awaiting_validation', 'Aguardando validação', 'amber'],
    ['paused', 'Pausada', 'neutral'],
  ] as const)('labels the routine situation %s', (situation, label, tone) => {
    // Stock-Count 07 · case 10
    const wrapper = mount(StatusBadge, { props: { kind: 'routine', status: situation } })

    expect(wrapper.text()).toBe(label)
    expect(wrapper.findComponent(BaseBadge).props('tone')).toBe(tone)
  })

  it.each([
    ['draft', 'Rascunho', 'neutral'],
    ['in_progress', 'Em andamento', 'brand'],
    ['awaiting_validation', 'Aguardando validação', 'amber'],
    ['completed', 'Concluída', 'success'],
    ['cancelled', 'Cancelada', 'danger'],
  ] as const)('labels the execution status %s', (status, label, tone) => {
    // Stock-Count 07 · case 10
    const wrapper = mount(StatusBadge, { props: { kind: 'execution', status } })

    expect(wrapper.text()).toBe(label)
    expect(wrapper.findComponent(BaseBadge).props('tone')).toBe(tone)
  })
})
