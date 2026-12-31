import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { CYCLE_ROUTE_NAME } from '../constants'
import { CYCLE_SALES, CYCLES } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import CyclesTable from './CyclesTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
})

async function mountTable(cycles = CYCLES) {
  const empty = { render: () => null }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', component: empty },
      { path: '/contagem/cmv/ciclos/:executionId', name: CYCLE_ROUTE_NAME, component: empty },
    ],
  })
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(CyclesTable, { cycles })) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
}

describe('CyclesTable', () => {
  it('is a table on the desktop, one row per closed cycle', async () => {
    // Responsive review 2026-12-14
    mockScreenWidth(1280)
    await mountTable()

    expect(wrapper!.findAll('tbody tr')).toHaveLength(3)
    expect(wrapper!.find('[data-part="card"]').exists()).toBe(false)
  })

  it('turns each cycle into a card on a phone, with the span, the closing, the CMV and the situation', async () => {
    // Responsive review 2026-12-14: the "Situação" column was cut off and the span took five lines
    mockScreenWidth(390)
    await mountTable()

    const cards = wrapper!.findAll('[data-part="card"]')
    expect(wrapper!.find('table').exists()).toBe(false)
    expect(cards).toHaveLength(3)
    expect(cards.map((card) => card.get('[data-part="cycle-span"]').text())).toEqual(['01/11 22:35 a 08/11 22:41', '08/11 22:41 a 22/11 22:40', '22/11 22:40 a 29/11 22:48'])
    expect(cards.map((card) => card.get('[data-part="cycle-code"]').text())).toEqual(['CT-0030', 'CT-0036', 'CT-0041'])
    expect(cards[0]!.get('[data-part="cycle-code"]').element.tagName).toBe('A')
    expect(cards.map((card) => card.get('[data-part="cycle-total"]').text())).toEqual(['R$ 689,40', 'R$ 1.436,05', 'R$ 761,20'])
    expect(cards.map((card) => card.get('[data-part="cycle-situation"]').text())).toEqual(['Fechado', 'Fechado', 'Revisado em 06/12'])
  })
})

describe('CyclesTable with the sales read (Stock-Count 61 · case 16)', () => {
  const SOLD = [
    { ...CYCLES[0]!, revenue: '2800.00', cmv_percent: '24.62', sales: CYCLE_SALES },
    { ...CYCLES[1]!, sales: { ...CYCLE_SALES, reasons: ['missing_days', 'missing_value'] } },
    { ...CYCLES[2]!, sales: { ...CYCLE_SALES, reasons: ['sales_day_unconfirmed'] } },
  ]
  const column = (part: string) => wrapper!.findAll(`[data-part="${part}"]`).map((node) => node.text())
  const headers = () => wrapper!.findAll('thead th').map((node) => node.text())

  it('keeps the four columns of today without the sales', async () => {
    mockScreenWidth(1280)
    await mountTable()
    expect(headers()).toEqual(['Ciclo', 'Contagem', 'CMV fechado', 'Situação'])
  })

  it('has the revenue and the CMV %, or the first reason with the way to the cycle', async () => {
    mockScreenWidth(1280)
    await mountTable(SOLD)
    expect(headers()).toEqual(['Ciclo', 'Contagem', 'CMV fechado', 'Faturamento', 'CMV %', 'Situação'])
    expect(column('cycle-revenue')).toEqual(['R$ 2.800,00', '—', '—'])
    expect(column('cycle-percent')).toEqual(['24,6%', 'Faltam vendas', 'Dia não confirmado'])
    expect(wrapper!.findAll('[data-part="cycle-percent"] a').map((node) => node.attributes('href'))).toEqual(
      [SOLD[1]!, SOLD[2]!].map((cycle) => `/contagem/cmv/ciclos/${cycle.end.execution.id}`),
    )
  })

  it('puts both in the card on a phone', async () => {
    mockScreenWidth(390)
    await mountTable(SOLD)
    expect(column('cycle-revenue')).toEqual(['R$ 2.800,00', '—', '—'])
    expect(column('cycle-percent')).toEqual(['24,6%', 'Faltam vendas', 'Dia não confirmado'])
  })
})
