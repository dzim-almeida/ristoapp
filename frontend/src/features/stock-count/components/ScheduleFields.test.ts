import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseChipGroup } from '@/shared/components'

import { ROUTINE_PREVIEW } from '../test-support/fixtures'
import ScheduleFields from './ScheduleFields.vue'

function mountFields(props: Record<string, unknown>) {
  return mount(ScheduleFields, {
    props: { frequency: 'weekly', weekdays: [1], monthDay: null, startsOn: null, scheduledTime: '08:30', preview: null, ...props },
  })
}

describe('ScheduleFields', () => {
  it('shows the field of each frequency', () => {
    // Stock-Count 09 · case 06
    const weekly = mountFields({ frequency: 'weekly' })
    expect(weekly.findComponent(BaseChipGroup).exists()).toBe(true)
    expect(weekly.text()).not.toContain('Dia do mês')

    const monthly = mountFields({ frequency: 'monthly' })
    expect(monthly.findComponent(BaseChipGroup).exists()).toBe(false)
    expect(monthly.text()).toContain('Dia do mês')
    expect(monthly.text()).toContain('Em meses mais curtos, vale o último dia.')

    const biweekly = mountFields({ frequency: 'biweekly' })
    expect(biweekly.text()).toContain('A partir de')
    expect(biweekly.text()).toContain('A cada 14 dias a partir desta data.')

    const daily = mountFields({ frequency: 'daily' })
    expect(daily.findComponent(BaseChipGroup).exists()).toBe(false)
    expect(daily.text()).not.toContain('Dia do mês')
    expect(daily.text()).not.toContain('A partir de')
  })

  it('offers the days from Sunday and hands ISO weekdays back', async () => {
    const wrapper = mountFields({ weekdays: [1] })
    const chips = wrapper.getComponent(BaseChipGroup)

    expect(chips.props('options').map((option: { label: string }) => option.label)).toEqual(['DOM', 'SEG', 'TER', 'QUA', 'QUI', 'SEX', 'SÁB'])
    chips.vm.$emit('update:modelValue', ['7', '1', '3'])
    expect(wrapper.emitted('update:weekdays')?.at(-1)).toEqual([[7, 1, 3]])
  })

  it('shows the next occurrences of the server, or how to see them', () => {
    // Stock-Count 09 · case 07
    expect(mountFields({ preview: ROUTINE_PREVIEW }).get('[data-part="next-dates"]').text()).toBe(
      'Próximas ocorrências: Ter 24/11 · Ter 01/12 · Ter 08/12. O horário só ordena a lista do dia; o atraso conta por dia.',
    )
    expect(mountFields({ preview: null }).get('[data-part="next-dates"]').text()).toBe(
      'Preencha a frequência para ver as próximas ocorrências.',
    )
  })

  it('shows the error of the days', () => {
    expect(mountFields({ weekdays: [], weekdaysError: 'Escolha ao menos um dia da semana.' }).text()).toContain(
      'Escolha ao menos um dia da semana.',
    )
  })

  it('hands "A partir de" back as a day, and keeps an impossible one as typed', async () => {
    const wrapper = mountFields({ frequency: 'biweekly', startsOn: '2026-11-03' })
    const input = wrapper.get('[data-field="startsOn"] input')
    expect((input.element as HTMLInputElement).value).toBe('03/11/2026')

    await input.setValue('10/11/2026')
    expect(wrapper.emitted('update:startsOn')?.at(-1)).toEqual(['2026-11-10'])

    await input.setValue('31/02/2026')
    await wrapper.setProps({ startsOn: null })
    expect(wrapper.emitted('update:startsOn')?.at(-1)).toEqual([null])
    expect((input.element as HTMLInputElement).value).toBe('31/02/2026')
  })

  it('selects the time on focus, so what is typed replaces it', async () => {
    // F15 (2026-12-04): typing over "08:00" without erasing kept "08:00" (the mask drops the rest)
    const wrapper = mount(ScheduleFields, {
      attachTo: document.body,
      props: { frequency: 'weekly', weekdays: [1], monthDay: null, startsOn: null, scheduledTime: '08:00', preview: null },
    })
    const input = wrapper.get('[data-field="scheduledTime"] input').element as HTMLInputElement
    input.focus()
    await input.dispatchEvent(new FocusEvent('focus'))
    expect([input.selectionStart, input.selectionEnd]).toEqual([0, 5])
    wrapper.unmount()
  })
})
