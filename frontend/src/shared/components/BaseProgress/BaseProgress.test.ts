import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseProgress from './BaseProgress.vue'

function fillWidth(wrapper: ReturnType<typeof mount>): string {
  return (wrapper.get('[data-part="fill"]').element as HTMLElement).style.width
}

describe('BaseProgress', () => {
  it('fills in proportion to value and max', () => {
    // UI 17 · case 01
    const wrapper = mount(BaseProgress, { props: { value: 6, max: 15, label: 'Progresso' } })

    const bar = wrapper.get('[role="progressbar"]')
    expect(bar.attributes('aria-valuenow')).toBe('6')
    expect(bar.attributes('aria-valuemin')).toBe('0')
    expect(bar.attributes('aria-valuemax')).toBe('15')
    expect(fillWidth(wrapper)).toBe('40%')
  })

  it.each([
    [-3, '0%', '0'],
    [20, '100%', '15'],
  ])('clamps the fill and aria-valuenow when value is %s', (value, width, now) => {
    // UI 17 · case 02
    const wrapper = mount(BaseProgress, { props: { value, max: 15, label: 'Progresso' } })

    expect(fillWidth(wrapper)).toBe(width)
    expect(wrapper.get('[role="progressbar"]').attributes('aria-valuenow')).toBe(now)
  })

  it('draws an empty bar when max is zero', () => {
    // UI 17 · case 03
    const wrapper = mount(BaseProgress, { props: { value: 4, max: 0, label: 'Progresso' } })

    expect(fillWidth(wrapper)).toBe('0%')
    expect(wrapper.get('[role="progressbar"]').attributes('aria-valuenow')).toBe('0')
  })

  it('uses the label as the accessible name', () => {
    // UI 17 · case 04
    const wrapper = mount(BaseProgress, {
      props: { value: 6, max: 15, label: 'Progresso da contagem: 6 de 15 insumos' },
    })

    expect(wrapper.get('[role="progressbar"]').attributes('aria-label')).toBe(
      'Progresso da contagem: 6 de 15 insumos',
    )
  })

  it('defaults to max 100, the brand tone and the md size', () => {
    const wrapper = mount(BaseProgress, { props: { value: 25, label: 'Progresso' } })

    expect(wrapper.get('[role="progressbar"]').attributes('aria-valuemax')).toBe('100')
    expect(fillWidth(wrapper)).toBe('25%')
    expect(wrapper.get('[data-part="fill"]').classes()).toContain('bg-primary')
    expect(wrapper.get('[role="progressbar"]').classes()).toContain('h-2')
  })

  it.each([
    ['success', 'bg-success'],
    ['amber', 'bg-amber'],
    ['danger', 'bg-danger'],
  ] as const)('paints the %s tone', (tone, colorClass) => {
    // UI 17 · case 05
    const wrapper = mount(BaseProgress, { props: { value: 1, max: 2, label: 'Progresso', tone } })

    expect(wrapper.get('[data-part="fill"]').classes()).toContain(colorClass)
  })

  it('is 4 px tall with the sm size', () => {
    // UI 17 · case 05
    const wrapper = mount(BaseProgress, { props: { value: 1, max: 2, label: 'Progresso', size: 'sm' } })

    expect(wrapper.get('[role="progressbar"]').classes()).toContain('h-1')
  })
})
