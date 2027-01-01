import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { NOVEMBER_PERIODS } from '../../test-support/fixtures'
import type { CountOption, Periods } from '../../types'
import PeriodCustom from './PeriodCustom.vue'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-12-10T12:00:00Z'))
})
afterEach(() => vi.useRealTimers())

const OLD: CountOption = {
  id: '00000000-0000-4000-8000-000000000099', code: 'CT-0000', day: '2026-07-20', complete: false, closes_cycle: false,
} // prettier-ignore
const PERIODS: Periods = { ...NOVEMBER_PERIODS, counts: [...NOVEMBER_PERIODS.counts, OLD] }

function render(periods = PERIODS) {
  const wrapper = mount(PeriodCustom, { props: { periods } })
  return {
    wrapper,
    row: (code: string) => wrapper.findAll('[data-option]').find((each) => each.text().includes(code))!,
    fields: () => wrapper.findAll('dd').map((field) => field.text()),
    summary: () => wrapper.get('[aria-live="polite"]').text(),
    button: (text: string) => wrapper.findAll('button').find((each) => each.text() === text)!,
  }
}

describe('PeriodCustom', () => {
  it('marks the two ends and what is between them', async () => {
    // Dashboard 08 · case 11
    const { row, fields, summary, button, wrapper } = render()
    expect(fields()).toEqual(['Escolha na lista', 'Escolha na lista'])
    expect(button('Aplicar').attributes('disabled')).toBeDefined()
    expect(row('CT-0000').attributes('disabled')).toBeDefined()
    expect(row('CT-0000').text()).toBe('CT-000020/07/2026Incompleta')

    await row('CT-0001').trigger('click')
    expect(fields()).toEqual(['CT-0001 · 12/10', 'Escolha na lista'])
    await row('CT-0004').trigger('click')

    expect(fields()).toEqual(['CT-0001 · 12/10', 'CT-0004 · 03/12'])
    expect(row('CT-0004').text()).toBe('CT-000403/12/2026Última')
    expect(row('CT-0001').text()).toBe('CT-000112/10/2026Primeira')
    expect(wrapper.findAll('[data-between="true"]').map((each) => each.text().slice(0, 7))).toEqual(['CT-0003', 'CT-0002'])
    expect(summary()).toBe('3 ciclos · 12/10 a 03/12O CMV vai da primeira contagem escolhida até a última.')

    await button('Aplicar').trigger('click')
    const [last, , , first] = NOVEMBER_PERIODS.counts
    expect(wrapper.emitted('apply')).toEqual([[{ period: 'custom', firstCountId: first!.id, lastCountId: last!.id }]])
  })

  it('does not apply a range without a complete cycle, and cancels without a word', async () => {
    // case 12
    const counts = PERIODS.counts.map((count) => ({ ...count, closes_cycle: false }))
    const { row, summary, button, wrapper } = render({ ...PERIODS, counts })
    await row('CT-0003').trigger('click')
    await row('CT-0004').trigger('click')

    expect(summary()).toBe('Nenhum ciclo completo entre as duas contagens.')
    expect(button('Aplicar').attributes('disabled')).toBeDefined()

    await button('Cancelar').trigger('click')
    expect(wrapper.emitted('apply')).toBeUndefined()
    expect(wrapper.emitted('back')).toHaveLength(1)
  })

  it('opens with the range in use', () => {
    const { first_count, last_count } = NOVEMBER_PERIODS.selected
    const { fields } = render({ ...PERIODS, selected: { ...PERIODS.selected, period: 'custom', first_count, last_count } })
    expect(fields()).toEqual(['CT-0002 · 26/10', 'CT-0004 · 03/12'])
  })
})
