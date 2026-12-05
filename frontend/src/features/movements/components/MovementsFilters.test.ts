import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseSelect } from '@/shared/components'

import MovementsFilters from './MovementsFilters.vue'

function mountFilters(props: Record<string, unknown> = {}) {
  return mount(MovementsFilters, {
    props: {
      searchText: '',
      type: null,
      origin: null,
      categoryId: null,
      period: 'mes',
      range: { start: null, end: null },
      maxDay: '2026-12-05',
      categories: [],
      ...props,
    },
  })
}
const periodSelect = (wrapper: ReturnType<typeof mountFilters>) =>
  wrapper.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Período (data do fato)')

describe('MovementsFilters', () => {
  it('names the period filter by the date of the fact', () => {
    // Transactions 21 · case 9
    const wrapper = mountFilters()

    expect(periodSelect(wrapper)).toBeDefined()
  })

  it('shows the dashboard period only in that mode, in the local time, and "Limpar" goes back to the default', async () => {
    // Transactions 21 · case 4
    const plain = mountFilters()
    expect(plain.find('[data-part="panel-period"]').exists()).toBe(false)
    expect(periodSelect(plain)!.props('options').map((option: { label: string }) => option.label)).not.toContain('Período do painel')

    const wrapper = mountFilters({ period: 'painel', range: { start: '2026-11-23T07:00:00.000Z', end: '2026-11-30T07:00:00.000Z' } })
    const chip = wrapper.get('[data-part="panel-period"]')
    expect(chip.text()).toContain('Período do painel: 23/11, 04:00 a 30/11, 04:00')
    expect(chip.text()).toContain('O dia do painel vira às 4 h.')
    expect(periodSelect(wrapper)!.props('options').map((option: { label: string }) => option.label)).toContain('Período do painel')
    expect(wrapper.find('[aria-label="Período personalizado"]').exists()).toBe(false)

    await chip.findAll('button').find((node) => node.text() === 'Limpar')!.trigger('click')
    expect(wrapper.emitted('update:period')).toEqual([['mes']])
  })
})
