import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { EVENTS, NOW } from '../test-support/fixtures'
import EventTimeline from './EventTimeline.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('EventTimeline', () => {
  it('lists the five events of the frame, newest first', async () => {
    // Stock-Count 12 · case 13
    wrapper = mount(EventTimeline, { props: { events: EVENTS, origin: 'Bebidas e Bar', now: NOW } })
    const lines = wrapper.findAll('[data-part="event"]')
    expect(lines.map((line) => line.get('[data-part="event-time"]').text())).toEqual(['10:02', '09:40', '09:15', '08:05', '07:32'])
    expect(lines.map((line) => line.get('[data-part="event-title"]').text())).toEqual([
      'Contagem validada',
      'Recontagem pedida',
      // Stock-Count 20: the oldest sending is the cut of the CMV
      'Contagem enviada (corte)',
      'Item excluído',
      'Contagem iniciada',
    ])
    expect(lines[1]!.get('[data-part="event-detail"]').text()).toBe('Vodka Importada 1 L: "Diferença de 4 garrafas parece erro de contagem." Rodada 2.')
    expect(lines[4]!.get('[data-part="event-detail"]').text()).toBe('Bebidas e Bar, modalidade cega.')
  })

  it('folds on phones and opens with "Mostrar histórico"', async () => {
    // Stock-Count 12 · case 14
    const matchMedia = window.matchMedia
    window.matchMedia = ((query: string) => ({ matches: false, media: query, addEventListener: () => {}, removeEventListener: () => {} })) as unknown as typeof window.matchMedia
    wrapper = mount(EventTimeline, { props: { events: EVENTS, origin: 'Bebidas e Bar', now: NOW } })
    expect((wrapper.get('#timeline-list').element as HTMLElement).style.display).toBe('none')
    await wrapper.findAll('button').find((button) => button.text() === 'Mostrar histórico')!.trigger('click')
    expect((wrapper.get('#timeline-list').element as HTMLElement).style.display).toBe('')
    window.matchMedia = matchMedia
  })

  it('puts "Mostrar histórico" under the header on a phone, not squeezed beside the title', () => {
    // Responsive review 2026-12-14: the title broke into three lines beside the button
    const matchMedia = window.matchMedia
    window.matchMedia = ((query: string) => ({ matches: false, media: query, addEventListener: () => {}, removeEventListener: () => {} })) as unknown as typeof window.matchMedia
    wrapper = mount(EventTimeline, { props: { events: EVENTS, origin: 'Bebidas e Bar', now: NOW } })

    const toggle = wrapper.get('[data-part="timeline-toggle"]')
    expect(toggle.text()).toBe('Mostrar histórico')
    const header = wrapper.get('#timeline-title').element.closest('div.border-b')!
    expect(header.contains(toggle.element)).toBe(false)
    window.matchMedia = matchMedia
  })

  it('shows its own error with "Tentar novamente"', () => {
    // Stock-Count 12 · case 35 (the view keeps the result)
    wrapper = mount(EventTimeline, { props: { events: [], origin: '', now: NOW, error: true } })
    expect(wrapper.get('[data-part="timeline-error"]').text()).toContain('Não foi possível carregar o histórico.')
    expect(wrapper.text()).toContain('Tentar novamente')
  })
})
