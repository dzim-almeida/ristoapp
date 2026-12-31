import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { MISSING_DAYS } from '../fixtures'
import type { MissingDays as Missing } from '../types'
import MissingDays from './MissingDays.vue'

const missing = (ranges: Missing['ranges']): Missing => ({
  since: '2026-09-14',
  ranges,
  total_days: ranges.reduce((total, range) => total + range.days, 0),
})
const gap = (start: string, end: string, days: number) => ({ start, end, days })

const mountDays = (data: Missing, canPost = true) => mount(MissingDays, { props: { missing: data, canPost }, attachTo: document.body })
const lines = (wrapper: ReturnType<typeof mountDays>) => wrapper.findAll('[data-part="range-line"]').map((line) => line.text())
const button = (wrapper: ReturnType<typeof mountDays>, name: string) =>
  wrapper.findAll('button').find((node) => (node.attributes('aria-label') ?? node.text()) === name)!

describe('MissingDays', () => {
  it('says one day is missing and names it with its weekday', () => {
    // Sales 41 · case 04
    const wrapper = mountDays(missing([gap('2026-12-08', '2026-12-08', 1)]))

    expect(wrapper.get('[data-part="title"]').text()).toBe('Falta 1 dia de vendas')
    expect(wrapper.text()).toContain('Nos últimos 90 dias, entre os lançamentos que você já fez.')
    expect(lines(wrapper)).toEqual(['Ter 08/12'])
  })

  it('shows each range with its days and both actions named by the range', async () => {
    const wrapper = mountDays(MISSING_DAYS)

    expect(wrapper.get('[data-part="title"]').text()).toBe('Faltam 4 dias de vendas')
    expect(lines(wrapper)).toEqual(['Ter 10/11', '27/10 a 29/10 · 3 dias'])
    await button(wrapper, 'Lançar vendas de 27/10 a 29/10').trigger('click')
    await button(wrapper, 'Marcar sem vendas de 10/11').trigger('click')
    expect(wrapper.emitted('post')).toEqual([[MISSING_DAYS.ranges[1]]])
    expect(wrapper.emitted('mark')).toEqual([[MISSING_DAYS.ranges[0]]])
  })

  it('shows three of five ranges until "Ver todos (5)"', async () => {
    const ranges = [1, 3, 5, 7, 9].map((day) => gap(`2026-11-0${day}`, `2026-11-0${day}`, 1))
    const wrapper = mountDays(missing(ranges))

    expect(lines(wrapper)).toHaveLength(3)
    await button(wrapper, 'Ver todos (5)').trigger('click')
    expect(lines(wrapper)).toHaveLength(5)
    expect(button(wrapper, 'Ver todos (5)')).toBeUndefined()
  })

  it('counts a long range', () => {
    const wrapper = mountDays(missing([gap('2026-10-01', '2026-11-09', 40)]))

    expect(wrapper.get('[data-part="title"]').text()).toBe('Faltam 40 dias de vendas')
    expect(lines(wrapper)).toEqual(['01/10 a 09/11 · 40 dias'])
  })

  it('shows nothing when no day is missing, and no "Lançar" without the route', () => {
    expect(mountDays(missing([])).html()).toBe('<!--v-if-->')
    expect(button(mountDays(MISSING_DAYS, false), 'Lançar vendas de 10/11')).toBeUndefined()
  })

  it('takes the delay as its first line, so the page has one warning and not two', async () => {
    const wrapper = mount(MissingDays, { props: { missing: MISSING_DAYS, canPost: true, late: { until: '2026-11-09', days: 10, frequency: 'semanal' } } })

    expect(wrapper.get('[data-part="title"]').text()).toBe('Faltam vendas para lançar')
    expect(wrapper.get('[data-part="late"]').text()).toContain('Vendas lançadas até 09/11, há 10 dias')
    expect(wrapper.get('[data-part="late"]').text()).toContain('Sua frequência é semanal.')
    expect(wrapper.text()).toContain('E 4 dias entre os lançamentos que você já fez, nos últimos 90 dias:')
    await wrapper.get('[data-part="late"] button').trigger('click')
    expect(wrapper.emitted('postLate')).toHaveLength(1)
  })
})
