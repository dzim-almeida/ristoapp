import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ROUTES } from '../constants'
import { FOUR_CYCLES, FOUR_CYCLES_IN_MONEY, NOVEMBER_CMV, NOVEMBER_PERIODS, THREE_MONTHS } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import { testRouter } from '../test-support/test-utils'
import type { Cmv } from '../types'
import type { Results } from '../utils'
import ResultsBlock from './ResultsBlock.vue'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

function show(results: Results = FOUR_CYCLES, sales: Cmv['sales'] = NOVEMBER_CMV.sales) {
  return mount(ResultsBlock, {
    props: { results, sales, selected: NOVEMBER_PERIODS.selected },
    global: { plugins: [testRouter(Object.values(ROUTES))] },
  })
}
type Block = ReturnType<typeof show>
const texts = (wrapper: Block, selector: string) => wrapper.findAll(selector).map((each) => each.text())
const headers = (wrapper: Block) => texts(wrapper, '[role="columnheader"]')
const JANUARY_TO_JUNE = ['06', '07', '08', '09', '10', '11'].map((month) => ({ ...THREE_MONTHS.months[0]!, month: `2026-${month}` }))
const BY_MONTH: Results = { ...THREE_MONTHS, chart_by: 'month', cycles: [], months: JANUARY_TO_JUNE }

describe('ResultsBlock', () => {
  it('shows the lines in percent, with their legend', () => {
    // case 09
    const wrapper = show()

    expect(wrapper.get('header').text()).toBe('Resultado por cicloEm % do faturamento de cada cicloCMV %Previsto pelas fichasAcima do previsto')
    expect(headers(wrapper)).toEqual(['Contagem final', 'Ciclo', 'Estoque contado', 'CMV', 'CMV %', 'Acima do previsto'])
    expect(texts(wrapper, '[data-part="values"]')).toEqual(['30,5%28,1%', '31,1%28,4%', '31,7%29,1%', '32,2%28,8%'])
    expect(texts(wrapper, '[data-part="mark"]')).toEqual(['26%', '28%', '30%', '32%', '34%'])
    expect(texts(wrapper, '[data-part="group"]')).toEqual(['Outubro', 'Novembro'])
    expect(texts(wrapper, '[data-part="column"]')[0]).toBe('28/09 a 12/10CT-0012')
    expect(wrapper.get('.sr-only').text()).toBe('CMV % de 30,5% em 12/10 a 32,2% em 03/12.')
  })

  it('shows the bars in R$ without sales, with the days and no legend', () => {
    const wrapper = show(FOUR_CYCLES_IN_MONEY)

    expect(wrapper.get('header').text()).toBe('Resultado por cicloCMV de cada ciclo, em R$. Os ciclos têm durações diferentes.')
    expect(headers(wrapper)).toEqual(['Contagem final', 'Ciclo', 'Dias', 'Estoque contado', 'CMV'])
    expect(texts(wrapper, '[data-part="value"]')).toEqual(['R$ 15.200', 'R$ 15.600', 'R$ 15.900', 'R$ 27.200'])
    expect(texts(wrapper, '[data-part="mark"]')).toEqual(['0 mil', '10 mil', '20 mil', '30 mil'])
    expect(texts(wrapper, '[data-part="column"]')[3]).toBe('09/11 a 03/1224 dias')
    expect(wrapper.find('[data-part="missing"]').exists()).toBe(false)
  })

  it('says why a cycle has no CMV in R$ either', () => {
    const last = FOUR_CYCLES_IN_MONEY.cycles[3]!
    const cycles = [...FOUR_CYCLES_IN_MONEY.cycles.slice(0, 3), { ...last, cmv: null, excluded: true, missing_at: { ...last.count, missing_items: 3 } }]

    expect(texts(show({ ...FOUR_CYCLES_IN_MONEY, cycles }), '[data-part="missing"]')).toEqual(['Sem CMV3 insumos não contados em 03/12'])
  })

  it('goes by month when there are too many cycles', () => {
    // case 10
    const wrapper = show(BY_MONTH)

    expect(wrapper.get('h3').text()).toBe('Resultado por mês')
    expect(headers(wrapper).slice(0, 2)).toEqual(['Mês', 'Ciclos'])
    expect(wrapper.findAll('[data-part="month"]')).toHaveLength(6)
    expect(wrapper.findAll('[data-part="total"]')).toHaveLength(1)
    expect(texts(wrapper, '[data-part="column"]')[0]).toBe('Jun2 ciclos')
    expect(wrapper.find('[data-part="group"]').exists()).toBe(false)
  })

  it('says why a cycle has no CMV %, in place of its point', () => {
    const last = FOUR_CYCLES.cycles[3]!
    const sales = { ...last.sales!, reasons: ['missing_days'], missing_days: [{ start: '2026-11-30', end: '2026-12-03' }] }
    const cycles = [...FOUR_CYCLES.cycles.slice(0, 3), { ...last, cmv_percent: null, forecast_percent: null, above_forecast_percent: null, sales }]
    const wrapper = show({ ...FOUR_CYCLES, cycles })

    expect(texts(wrapper, '[data-part="missing"]')).toEqual(['Sem CMV\u00a0%Faltam vendas de 4 dias'])
    expect(wrapper.findAll('[data-part="dots"]')).toHaveLength(3)
    // On a phone there is no room for the reason
    mockScreenWidth(390)
    expect(texts(show({ ...FOUR_CYCLES, cycles }), '[data-part="missing"]')).toEqual(['Sem CMV\u00a0%'])
  })

  it('draws a negative CMV under zero', () => {
    const cycles = FOUR_CYCLES_IN_MONEY.cycles.map((cycle, index) => (index === 2 ? { ...cycle, cmv: '-3000.00' } : cycle))

    const wrapper = show({ ...FOUR_CYCLES_IN_MONEY, cycles })
    expect(texts(wrapper, '[data-part="mark"]')[0]).toBe('−10 mil')
    expect(texts(wrapper, '[data-part="value"]')[2]).toBe('−R$ 3.000')
  })

  it('shows each note only when it is true', () => {
    // case 11
    expect(show().find('[data-part="notes"]').exists()).toBe(false)
    const partial = { ...FOUR_CYCLES, total: { ...FOUR_CYCLES.total, cycles_with_revenue: 1 } }
    expect(texts(show(partial, { ...NOVEMBER_CMV.sales!, ignored_products: 1 }), '[data-part="notes"] p')).toHaveLength(2)
  })

  it('fits twelve cycles on a phone without labels over each other', () => {
    mockScreenWidth(390)
    const cycles = Array.from({ length: 12 }, (_, index) => ({ ...FOUR_CYCLES.cycles[2]!, count: { ...FOUR_CYCLES.cycles[2]!.count, id: String(index) } }))
    const wrapper = show({ ...FOUR_CYCLES, cycles })

    // Columns of 23.5 px, values of 36: one in two
    expect(wrapper.findAll('[data-part="dots"]')).toHaveLength(12)
    expect(wrapper.findAll('[data-part="values"]')).toHaveLength(6)
  })
})
