import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { EMPTY_PERIODS, NOVEMBER_PERIODS, OPEN_PERIODS } from '../../test-support/fixtures'
import type { Periods } from '../../types'
import PeriodOptions from './PeriodOptions.vue'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-12-10T12:00:00Z'))
})
afterEach(() => vi.useRealTimers())

const render = (periods: Periods = NOVEMBER_PERIODS) => {
  const wrapper = mount(PeriodOptions, { props: { periods }, attachTo: document.body })
  const options = () => wrapper.findAll('[data-option]').filter((option) => !option.attributes('data-month'))
  return {
    wrapper,
    options,
    texts: () => options().map((option) => option.findAll('span[data-text]').map((text) => text.text())),
    option: (title: string) => options().find((each) => each.text().includes(title))!,
    note: () => wrapper.get('[data-part="period-note"]').text(),
  }
}
const LAST_CYCLE: Periods = {
  ...NOVEMBER_PERIODS,
  selected: { ...NOVEMBER_PERIODS.selected, period: 'last_cycle', first_month: null, last_month: null, cycles: 1, start_day: '2026-11-09' },
}

describe('PeriodOptions', () => {
  it('offers each period with its dates', () => {
    // Dashboard 08 · case 05
    const { texts, wrapper } = render()

    expect(texts()).toEqual([
      ['Último ciclo', '09/11 a 03/12'],
      ['Últimos 3 ciclos', '12/10 a 03/12'],
      ['Personalizado', 'Escolha a primeira e a última contagem'],
      ['Últimos 3 meses', 'Setembro a novembro'],
      ['Ano', '2026, até a última contagem completa'],
      ['Da última contagem até hoje', 'Desde 03/12, sem CMV'],
    ])
    expect(wrapper.findAll('[data-part="period-label"]').map((label) => label.text())).toEqual(['Por ciclo', 'Por mês', 'Ciclo em aberto'])
    expect(wrapper.findAll('[aria-pressed="true"]').map((option) => option.text())).toEqual(['Novembro2 ciclos'])
  })

  it('marks the option in use and tells the one chosen', async () => {
    // case 05
    const { option, wrapper } = render(LAST_CYCLE)
    expect(option('Último ciclo').attributes('aria-pressed')).toBe('true')
    expect(option('Últimos 3 ciclos').attributes('aria-pressed')).toBe('false')

    for (const title of ['Último ciclo', 'Últimos 3 ciclos', 'Últimos 3 meses', 'Ano', 'Da última contagem']) {
      await option(title).trigger('click')
    }
    await option('Personalizado').trigger('click')

    expect(wrapper.emitted('select')).toEqual([
      [{ period: 'last_cycle' }],
      [{ period: 'last_3_cycles' }],
      [{ period: 'last_3_months' }],
      [{ period: 'year', year: 2026 }],
      [{ period: 'open' }],
    ])
    expect(wrapper.emitted('custom')).toHaveLength(1)
  })

  it('offers only what the restaurant has', () => {
    // case 06
    const { months, counts, last_cycle } = NOVEMBER_PERIODS
    const one: Periods = { ...LAST_CYCLE, last_3_cycles: { ...last_cycle! }, last_3_months: null, months: months.slice(0, 1) }
    expect(render(one).texts().map(([title]) => title)).toEqual(['Último ciclo', 'Personalizado', 'Ano', 'Da última contagem até hoje'])

    const two: Periods = { ...LAST_CYCLE, last_3_cycles: { ...last_cycle!, cycles: 2 } }
    expect(render(two).texts()[1]![0]).toBe('Últimos 2 ciclos')

    const single: Periods = {
      ...OPEN_PERIODS,
      selected: { ...OPEN_PERIODS.selected, stage: 'first_count' },
      ...{ last_cycle: null, last_3_cycles: null, last_3_months: null, months: [], years: [], counts: counts.slice(0, 1) },
    }
    const { texts, wrapper } = render(single)
    expect(texts()).toEqual([['Da última contagem até hoje', 'Desde 03/12, sem CMV']])
    expect(wrapper.text()).not.toContain('Por mês')
  })

  it('without a complete count there is nothing to choose', () => {
    // case 07
    const selected = { ...OPEN_PERIODS.selected, stage: 'no_count' as const, start_day: null, first_count: null, last_count: null }
    const none = { last_cycle: null, last_3_cycles: null, last_3_months: null, months: [], years: [], counts: [], open_since: null }
    const { options, note } = render({ selected, ...none })

    expect(options().map((option) => option.text())).toEqual(['Desde o início do uso'])
    expect(options()[0]!.attributes('aria-pressed')).toBe('true')
    expect(note()).toBe('Faça uma contagem completa para começar a acompanhar o CMV.')
  })

  it('explains the period in use', () => {
    // case 08
    expect(render().note()).toBe(
      'Novembro · 2 ciclos completosDados de 26/10 a 03/12. Cada ciclo entra no mês em que tem mais dias.',
    )
    expect(render(EMPTY_PERIODS).note()).toBe('Setembro · sem cicloCada ciclo entra no mês em que tem mais dias.')
    expect(render(LAST_CYCLE).note()).toBe(
      'Último cicloO CMV só pode ser calculado entre duas contagens completas. Por isso, o período segue as datas das contagens, e não o mês.',
    )
  })

  it('moves with the arrows through the options and the months', async () => {
    const { option, wrapper } = render()
    // Vue drops an event that bubbles to a listener attached at the same instant, and the clock is stopped
    vi.setSystemTime(new Date('2026-12-10T12:00:01Z'))
    const press = (key: string) => document.activeElement!.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }))
    const focused = () => document.activeElement!.textContent!.trim()

    ;(option('Último ciclo').element as HTMLElement).focus()
    press('ArrowDown')
    expect(focused()).toContain('Últimos 3 ciclos')
    press('ArrowDown')
    press('ArrowDown') // into the grid: the first month that can be chosen
    expect(focused()).toContain('Outubro')
    press('ArrowDown') // the last row: out of the grid
    expect(focused()).toContain('Últimos 3 meses')
    press('ArrowUp') // back, on the last month
    expect(focused()).toContain('Dezembro')
    press('ArrowUp')
    expect(focused()).toContain('Personalizado')
    wrapper.unmount()
  })
})
