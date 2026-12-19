import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { BaseChipGroup, BaseSelect } from '@/shared/components'

import PurchaseListScheduleCard from './PurchaseListScheduleCard.vue'

function mountCard(props: Record<string, unknown> = {}) {
  return mount(PurchaseListScheduleCard, {
    props: { frequency: 'weekly', weekdays: [1], monthDay: null, startsOn: '2026-12-07', preview: ['2026-12-19', '2026-12-21'], today: '2026-12-19', ...props },
  })
}

afterEach(() => vi.unstubAllGlobals())

describe('PurchaseListScheduleCard (Purchasing 16 §9.3)', () => {
  it('shows the chips Seg to Dom on a weekly list and hands the ISO weekdays back', async () => {
    // case 27
    const wrapper = mountCard()
    const chips = wrapper.getComponent(BaseChipGroup)

    expect(chips.props('options').map((option: { label: string }) => option.label)).toEqual(['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'])
    chips.vm.$emit('update:modelValue', ['1', '6'])
    expect(wrapper.emitted('update:weekdays')?.at(-1)).toEqual([[1, 6]])
  })

  it('puts the weekdays beside the frequency, and "Começa em" below them', () => {
    const wrapper = mountCard()
    const row = wrapper.get('[data-part="frequency-row"]')

    expect(row.find('[data-field="frequency"]').exists()).toBe(true)
    expect(row.find('[data-field="weekdays"]').exists()).toBe(true)
    expect(row.find('[data-field="startsOn"]').exists()).toBe(false)
    expect(wrapper.find('[data-field="startsOn"]').exists()).toBe(true)
  })

  it('keeps the frequency alone in its row on the other frequencies, "Começa em" still below', () => {
    const wrapper = mountCard({ frequency: 'daily', weekdays: [] })

    expect(wrapper.get('[data-part="frequency-row"]').find('[data-field="weekdays"]').exists()).toBe(false)
    expect(wrapper.find('[data-field="startsOn"]').exists()).toBe(true)
  })

  it('shows the day of the month with its hint on a monthly list, and neither days nor day on daily and biweekly', () => {
    // case 28
    const monthly = mountCard({ frequency: 'monthly', weekdays: [], monthDay: 5 })
    expect(monthly.text()).toContain('Dia do mês')
    expect(monthly.text()).toContain('Em meses mais curtos, vale o último dia.')
    expect(monthly.findComponent(BaseChipGroup).exists()).toBe(false)
    monthly.getComponent(BaseSelect).vm.$emit('update:modelValue', '12')
    expect(monthly.emitted('update:monthDay')?.at(-1)).toEqual([12])

    for (const frequency of ['daily', 'biweekly']) {
      const other = mountCard({ frequency, weekdays: [] })
      expect(other.findComponent(BaseChipGroup).exists()).toBe(false)
      expect(other.text()).not.toContain('Dia do mês')
    }
  })

  it('emits the change of the frequency', () => {
    const wrapper = mountCard()

    wrapper.getComponent({ name: 'BaseSegmentedControl' }).vm.$emit('update:modelValue', 'monthly')

    expect(wrapper.emitted('update:frequency')?.at(-1)).toEqual(['monthly'])
  })

  it('"Começa em" accepts 21/12/2026 as 2026-12-21, and an impossible day as null keeping the text', async () => {
    // case 29
    const wrapper = mountCard()
    const input = wrapper.get('input[name="purchase-list-starts-on"]')

    await input.setValue('21/12/2026')
    expect(wrapper.emitted('update:startsOn')?.at(-1)).toEqual(['2026-12-21'])

    await input.setValue('31/02/2026')
    expect(wrapper.emitted('update:startsOn')?.at(-1)).toEqual([null])
    expect((input.element as HTMLInputElement).value).toBe('31/02/2026')
  })

  it('shows the saved date as dd/mm/aaaa', () => {
    expect((mountCard().get('input[name="purchase-list-starts-on"]').element as HTMLInputElement).value).toBe('07/12/2026')
  })

  it('writes the preview with "hoje", the incomplete case and the inactive one', () => {
    // case 30
    expect(mountCard().get('[data-part="preview"]').text()).toBe('Próxima compra: hoje, sáb 19/12 · depois seg 21/12')
    expect(mountCard({ today: '2026-12-18' }).get('[data-part="preview"]').text()).toBe('Próxima compra: sáb 19/12 · depois seg 21/12')
    expect(mountCard({ weekdays: [], preview: [] }).get('[data-part="preview"]').text()).toBe('Escolha os dias para ver a próxima compra.')
    expect(mountCard({ status: 'inactive' }).get('[data-part="preview"]').text()).toBe('Lista inativa: fora do calendário.')
  })

  it('shows the error of each field', () => {
    const wrapper = mountCard({ weekdaysError: 'Escolha ao menos um dia da semana.', startsOnError: 'Informe a data no formato dd/mm/aaaa.' })

    expect(wrapper.text()).toContain('Escolha ao menos um dia da semana.')
    expect(wrapper.text()).toContain('Informe a data no formato dd/mm/aaaa.')
  })

  it('swaps the segmented control for a select on a phone, with the same options', () => {
    vi.stubGlobal('matchMedia', (query: string) => ({ matches: true, media: query, addEventListener: vi.fn(), removeEventListener: vi.fn(), addListener: vi.fn(), removeListener: vi.fn() }))
    const wrapper = mountCard()

    expect(wrapper.findComponent({ name: 'BaseSegmentedControl' }).exists()).toBe(false)
    const select = wrapper.getComponent(BaseSelect)
    expect(select.props('options').map((each: { label: string }) => each.label)).toEqual(['Diária', 'Semanal', 'Quinzenal', 'Mensal'])
    select.vm.$emit('update:modelValue', 'daily')
    expect(wrapper.emitted('update:frequency')?.at(-1)).toEqual(['daily'])
  })
})
