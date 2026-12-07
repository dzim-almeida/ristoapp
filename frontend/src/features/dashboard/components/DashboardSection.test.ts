import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import DashboardSection from './DashboardSection.vue'

describe('DashboardSection', () => {
  it('shows the label as h2, labelled by the section', () => {
    // Dashboard 07 §12, case 12
    const wrapper = mount(DashboardSection, { props: { label: 'VISÃO FINANCEIRA', state: 'ready', errorTitle: 'x' }, slots: { default: '<p>conteúdo</p>' } })

    expect(wrapper.find('h2').text()).toBe('VISÃO FINANCEIRA')
    expect(wrapper.attributes('aria-labelledby')).toBeTruthy()
  })

  it('shows the skeleton and aria-busy while pending', () => {
    const wrapper = mount(DashboardSection, { props: { label: 'x', state: 'pending', errorTitle: 'x' }, slots: { default: '<p>conteúdo</p>' } })

    expect(wrapper.attributes('aria-busy')).toBe('true')
    expect(wrapper.text()).not.toContain('conteúdo')
  })

  it('shows the error card instead of the content, and retries on the button', async () => {
    const wrapper = mount(DashboardSection, { props: { label: 'x', state: 'error', errorTitle: 'o estoque' }, slots: { default: '<p>conteúdo</p>' } })

    expect(wrapper.text()).toContain('Não foi possível carregar o estoque')
    expect(wrapper.text()).not.toContain('conteúdo')
    expect(wrapper.attributes('aria-busy')).toBeUndefined()
    await wrapper.find('button').trigger('click')
    expect(wrapper.emitted('retry')).toHaveLength(1)
  })

  it('shows the empty slot when empty, and the content when ready', () => {
    const empty = mount(DashboardSection, { props: { label: 'x', state: 'empty', errorTitle: 'x' }, slots: { empty: '<p>vazio</p>', default: '<p>conteúdo</p>' } })
    const ready = mount(DashboardSection, { props: { label: 'x', state: 'ready', errorTitle: 'x' }, slots: { default: '<p>conteúdo</p>' } })

    expect(empty.text()).toContain('vazio')
    expect(ready.text()).toContain('conteúdo')
  })

  it('shows the note on the right of the label', () => {
    const wrapper = mount(DashboardSection, { props: { label: 'x', note: 'Último ciclo · 23/11 a 29/11/2026', state: 'ready', errorTitle: 'x' } })

    expect(wrapper.text()).toContain('Último ciclo · 23/11 a 29/11/2026')
  })
})
