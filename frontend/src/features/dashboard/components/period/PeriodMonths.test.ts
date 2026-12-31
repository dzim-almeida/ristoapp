import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import PeriodMonths from './PeriodMonths.vue'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-11-20T12:00:00Z'))
})
afterEach(() => vi.useRealTimers())

const MONTHS = [
  { month: '2026-11', cycles: 2, excluded_cycles: 0 },
  { month: '2026-08', cycles: 1, excluded_cycles: 0 },
  { month: '2025-06', cycles: 0, excluded_cycles: 1 },
]
const render = (year = 2026, selected: string | null = '2026-11') =>
  mount(PeriodMonths, {
    props: { year, 'onUpdate:year': () => {}, months: MONTHS, years: [2026, 2025], selected },
    attachTo: document.body,
  })

describe('PeriodMonths', () => {
  it('says how many cycles each month has and refuses the ones that cannot have any', async () => {
    // Dashboard 08 · case 09
    const wrapper = render()
    const cells = wrapper.findAll('[data-month]')
    expect(cells).toHaveLength(12)
    expect([cells[10]!.text(), cells[7]!.text(), cells[8]!.text()]).toEqual(['Novembro2 ciclos', 'Agosto1 ciclo', 'Setembrosem ciclo'])
    expect(cells[10]!.attributes('aria-pressed')).toBe('true')
    expect(cells[8]!.attributes('disabled')).toBeUndefined()
    expect(cells[11]!.attributes('disabled')).toBeDefined() // December has not come

    await cells[8]!.trigger('click')
    expect(wrapper.emitted('select')).toEqual([['2026-09']])
  })

  it('does not offer months before the first one with a cycle', () => {
    // case 09
    const cells = render(2025).findAll('[data-month]')
    expect(cells.map((cell) => cell.attributes('disabled') === undefined)).toEqual([...Array(5).fill(false), ...Array(7).fill(true)])
    expect(cells[5]!.text()).toBe('Junhosem ciclo')
  })

  it('stops the year at both ends', async () => {
    // case 09
    const wrapper = render()
    const [before, after] = [wrapper.get('button[aria-label="Ano anterior"]'), wrapper.get('button[aria-label="Próximo ano"]')]
    await after.trigger('click')
    expect(wrapper.emitted('update:year')).toBeUndefined()
    expect(after.attributes('aria-disabled')).toBe('true')

    await before.trigger('click')
    expect(wrapper.emitted('update:year')).toEqual([[2025]])
    expect(render(2025).get('button[aria-label="Ano anterior"]').attributes('aria-disabled')).toBe('true')
  })

  it('walks the grid with the four arrows, over the months that can be chosen', () => {
    // case 10
    const wrapper = render()
    const cells = wrapper.findAll('[data-month]')
    const press = (key: string) => {
      const event = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })
      document.activeElement!.dispatchEvent(event)
      return event.defaultPrevented
    }
    ;(cells[4]!.element as HTMLElement).focus()

    for (const [key, month] of [['ArrowDown', 'Agosto'], ['ArrowRight', 'Setembro'], ['ArrowRight', 'Outubro'], ['ArrowLeft', 'Setembro'], ['ArrowUp', 'Junho']]) {
      expect(press(key!)).toBe(true)
      expect(document.activeElement!.textContent).toContain(month)
    }
    ;(cells[10]!.element as HTMLElement).focus()
    expect(press('ArrowDown')).toBe(false) // out of the grid: the list goes on
    wrapper.unmount()
  })
})
