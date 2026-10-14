import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import BaseDateRangePicker, { type DateRange } from './BaseDateRangePicker.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountPicker(range: DateRange, props: Record<string, unknown> = {}) {
  const model = ref<DateRange>(range)
  const onUpdate = vi.fn((value: DateRange) => (model.value = value))
  wrapper = mount(
    { setup: () => () => h(BaseDateRangePicker, { ...props, modelValue: model.value, 'onUpdate:modelValue': onUpdate }) },
    { attachTo: document.body },
  )
  return { onUpdate, trigger: () => wrapper!.get('button') }
}

async function open(trigger: () => ReturnType<VueWrapper['get']>) {
  await trigger().trigger('click')
  await flushPromises()
}

const day = (text: string) =>
  [...document.querySelectorAll<HTMLElement>('[data-reka-calendar-cell-trigger]')].find(
    (cell) => cell.textContent?.trim() === text && !cell.hasAttribute('data-outside-view'),
  )!

describe('BaseDateRangePicker', () => {
  it('shows the placeholder without a period', () => {
    // UI-06 case 11
    const { trigger } = mountPicker({ start: null, end: null })

    expect(trigger().text()).toBe('Selecione o período')
  })

  it('shows the period in the trigger', () => {
    // UI-06 case 12
    const { trigger } = mountPicker({ start: '2026-10-01', end: '2026-10-13' })

    expect(trigger().text()).toBe('01/10/2026 – 13/10/2026')
  })

  it('emits the period as YYYY-MM-DD after the second day and closes', async () => {
    // UI-06 case 13 (the hover marks the range, as in the browser)
    const { onUpdate, trigger } = mountPicker({ start: '2026-10-01', end: '2026-10-13' })
    await open(trigger)

    day('5').click()
    await flushPromises()
    day('9').dispatchEvent(new MouseEvent('mouseenter'))
    day('9').click()
    await flushPromises()

    expect(onUpdate).toHaveBeenLastCalledWith({ start: '2026-10-05', end: '2026-10-09' })
    await vi.waitFor(() => expect(trigger().attributes('aria-expanded')).toBe('false'))
  })

  it('disables the days after max', async () => {
    // UI-06 case 14
    const { trigger } = mountPicker({ start: '2026-10-01', end: '2026-10-13' }, { max: '2026-10-13' })
    await open(trigger)

    expect(day('14').hasAttribute('data-disabled')).toBe(true)
    expect(day('13').hasAttribute('data-disabled')).toBe(false)
  })

  it('speaks Portuguese and starts the week on Sunday', async () => {
    // UI-06 case 15
    const { trigger } = mountPicker({ start: '2026-10-01', end: '2026-10-13' })
    await open(trigger)

    expect(document.body.textContent).toContain('outubro de 2026')
    expect(document.querySelector('th')!.textContent?.trim()).toBe('dom')
    expect(document.querySelector('button[aria-label="Mês anterior"]')).not.toBeNull()
    expect(document.querySelector('button[aria-label="Próximo mês"]')).not.toBeNull()
  })

  it('names the calendar in Portuguese for screen readers', async () => {
    // Final verification of the transactions series: reka-ui said "Event Date"
    const { trigger } = mountPicker({ start: '2026-10-01', end: '2026-10-13' })
    await open(trigger)

    const labels = [...document.querySelectorAll('[aria-label]')].map((node) => node.getAttribute('aria-label'))
    expect(labels).toContain('Calendário do período, outubro de 2026')
    expect(labels.some((label) => label?.includes('Event Date'))).toBe(false)
  })
})
