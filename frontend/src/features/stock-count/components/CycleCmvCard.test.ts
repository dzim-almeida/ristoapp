import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import type { Cycle } from '../schemas/cmv.schema'
import type { CycleStatus } from '../schemas/report.schema'
import { ADJUSTED_CYCLE, REPORT, SOLD_CYCLE, UNSOLD_CYCLE } from '../test-support/fixtures'
import CycleCmvCard from './CycleCmvCard.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

async function card(cycle: Cycle | null = REPORT.cycle, status: CycleStatus = 'closed') {
  wrapper?.unmount()
  wrapper = mount(CycleCmvCard, { props: { cycle, status } })
  await flushPromises()
  return wrapper
}

const cycleWith = (overrides: Partial<Cycle>): Cycle => ({ ...REPORT.cycle!, ...overrides })
const texts = (selector: string) => wrapper!.findAll(selector).map((node) => node.text())
const STOCK = '[data-part="ring-stock"]'
const COMPOSITION = '[data-part="ring-composition"]'
/** The legend of a ring as [line, label, value]. */
const legend = (ring: string) =>
  wrapper!.findAll(`${ring} [data-part="legend-line"]`).map((line) => [line.attributes('data-line'), line.get('dt').text(), line.get('dd').text()])

describe('CycleCmvCard (the "CMV do ciclo" card, G01i-1 with the rings)', () => {
  it('shows the closed cycle with the equation of the CMV', async () => {
    // Stock-Count 34 · case 1
    await card()
    expect(wrapper!.get('h2').text()).toBe('CMV do ciclo')
    expect(wrapper!.get('[data-part="cycle-seal"]').text()).toBe('CMV fechado')
    expect(wrapper!.get('[data-part="cycle-period"]').text()).toBe('De 22/11 às 22:40 a 29/11 às 22:48, entre duas contagens completas.')
    expect(texts('[data-part="eq-label"]')).toEqual(['Saldo inicial', 'Compras', 'Saldo final', 'CMV total'])
    expect(texts('[data-part="eq-value"]')).toEqual(['R$ 927,70', 'R$ 80,00', 'R$ 232,00', 'R$ 775,70'])
  })

  it('Stock-Count 43 cases 3 and 4: the block "Ajuste de custo" only in a cycle with an adjustment', async () => {
    await card(ADJUSTED_CYCLE)
    expect(texts('[data-part="eq-label"]')).toEqual(['Saldo inicial', 'Compras', 'Ajuste de custo', 'Saldo final', 'CMV total'])
    expect(texts('[data-part="eq-value"]')).toEqual(['R$ 4.060,00', 'R$ 0,00', 'R$ 510,00', 'R$ 2.850,00', 'R$ 700,00'])
    // A negative adjustment is subtracted by the operator, not by a sign on the value
    expect(wrapper!.get('[data-part="cycle-equation"]').text()).toMatch(/\+.*−.*Ajuste de custo.*−.*=/)
    expect(wrapper!.get(`${STOCK} h3`).text()).toBe('Estoque do ciclo · inicial + compras + ajuste')
    expect(wrapper!.get(`${STOCK} [data-part="ring-total"]`).text()).toBe('Total R$ 3.550,00')
    expect(legend(STOCK).at(-1)).toEqual(['adjustment', 'Ajuste de custo', 'R$ 510,00'])

    await card({ ...ADJUSTED_CYCLE, cost_adjustments_value: '55.00' })
    expect(wrapper!.get('[data-part="cycle-equation"]').text()).toMatch(/\+.*\+.*Ajuste de custo.*−.*=/)

    await card()
    expect(texts('[data-part="eq-label"]')).toHaveLength(4)
    expect(wrapper!.get(`${STOCK} h3`).text()).toBe('Estoque do ciclo · inicial + compras')
    expect(wrapper!.text()).not.toContain('Ajuste de custo')
  })

  it('uses the texts the user chose over the frame', async () => {
    // Stock-Count 34 · case 2
    await card()
    expect(wrapper!.get('[data-part="equation-title"]').text()).toBe('Cálculo do CMV')
    expect(wrapper!.text()).not.toMatch(/Compras · Entrada|Ficou/)
  })

  it('draws the stock of the cycle with its total, its center and a legend without percentages', async () => {
    // Stock-Count 34 · case 3
    await card()
    expect(wrapper!.get(`${STOCK} [data-part="ring-total"]`).text()).toBe('Total R$ 1.007,70')
    expect(wrapper!.get(`${STOCK} [data-part="ring-center"]`).text()).toContain('R$ 1.007,70')
    expect(wrapper!.get(`${STOCK} [data-part="ring-center"]`).text()).toContain('estoque do ciclo')
    expect(legend(STOCK)).toEqual([
      ['cmv', 'CMV', 'R$ 775,70'],
      ['stock', 'Estoque final', 'R$ 232,00'],
      ['purchases', 'Compras', 'R$ 80,00'],
      ['opening', 'Estoque inicial', 'R$ 927,70'],
    ])
    expect(wrapper!.findAll(`${STOCK} [data-part="ring-arc"]`)).toHaveLength(2)
    expect(wrapper!.find(`${STOCK} [data-part="ring-stripes"]`).exists()).toBe(true)
  })

  it('writes the share of the stock of the cycle with the percentage of the API', async () => {
    // Stock-Count 34 · case 4
    await card()
    expect(wrapper!.get('[data-part="stock-share"]').text()).toBe('CMV: 77,0% do estoque do ciclo.')
    await card(cycleWith({ stock_cmv_percent: '65.4' }))
    expect(wrapper!.get('[data-part="stock-share"]').text()).toBe('CMV: 65,4% do estoque do ciclo.')
  })

  it('draws the composition of the CMV in the order of the frame, with the sales without a value', async () => {
    // Stock-Count 34 · cases 5 and 6
    await card(cycleWith({ revenue: '9999.00' }))
    expect(wrapper!.get(`${COMPOSITION} [data-part="ring-total"]`).text()).toBe('Total R$ 775,70')
    expect(wrapper!.get(`${COMPOSITION} [data-part="ring-center"]`).text()).toContain('R$ 775,70')
    expect(wrapper!.get(`${COMPOSITION} [data-part="ring-center"]`).text()).toContain('CMV TOTAL')
    expect(legend(COMPOSITION)).toEqual([
      ['unexplained', 'Não explicado', 'R$ 678,70'],
      ['production', 'Produção', 'R$ 81,80'],
      ['adjustments', 'Ajustes', 'R$ 12,00'],
      ['losses', 'Perdas', 'R$ 3,20'],
      ['sales', 'Vendas', '–'],
    ])
  })

  it('puts the surpluses and the negative parts below a divider, with "−" and no slice', async () => {
    // Stock-Count 34 · case 7 (Q2-A)
    await card(cycleWith({ total: '760.70', composition: { ...REPORT.cycle!.composition, surpluses: '10.00', others: '-5.00' } }))
    expect(legend(COMPOSITION).slice(-2)).toEqual([
      ['surpluses', 'Sobras', '− R$ 10,00'],
      ['others', 'Outros', '− R$ 5,00'],
    ])
    expect(wrapper!.get(`${COMPOSITION} [data-line="surpluses"]`).classes()).toContain('border-t')
    expect(wrapper!.findAll(`${COMPOSITION} [data-part="ring-arc"]`).map((arc) => arc.attributes('data-arc'))).toEqual(['unexplained', 'production', 'adjustments', 'losses'])
  })

  it('has no cascade, no bar, no old legend and nothing of sales or exactness', async () => {
    // Stock-Count 34 · case 8
    await card()
    for (const part of ['cascade-line', 'cascade-section', 'bar-spent', 'bar-stock']) expect(wrapper!.find(`[data-part="${part}"]`).exists()).toBe(false)
    expect(wrapper!.text()).not.toMatch(/Aumenta o CMV|Reduz o CMV|Valor de estoque|Exato|faturamento|semana/)
  })

  it('says why a count has no CMV of the cycle, with the texts of the spec and no value', async () => {
    // Stock-Count 34 · case 9 (Stock-Count 32 §10.7)
    const messages = {
      not_a_closing: 'Contagem parcial: não fecha ciclo. O CMV só fecha com uma contagem completa.',
      first_closing: 'Primeiro fechamento: o CMV começa no próximo.',
      incomplete: 'Ciclo incompleto: faltam insumos sem medição.',
    } as const
    for (const [status, message] of Object.entries(messages)) {
      await card(null, status as CycleStatus)
      expect(wrapper!.get('[data-part="cycle-status"]').text()).toBe(message)
      expect(wrapper!.find('[data-part="eq-value"]').exists()).toBe(false)
      expect(wrapper!.find('svg circle, [data-part="legend-line"]').exists()).toBe(false)
      expect(wrapper!.text()).not.toMatch(/R\$/)
    }
  })

  it('explains the average cost only in a cycle with a partial count (D8)', async () => {
    // Stock-Count 34 · case 10
    await card()
    expect(wrapper!.find('[data-part="cycle-partial-note"]').exists()).toBe(false)
    await card(cycleWith({ partial_counts: 1 }))
    expect(wrapper!.get('[data-part="cycle-partial-note"]').text()).toContain('Uma contagem parcial no meio do ciclo pode mudar o custo médio')
  })

  it('has no stock ring and no share without stock in the cycle, and only the track in the composition', async () => {
    // Stock-Count 34 · case 11
    const none = { sales: null, unexplained: '0.00', production: '0.00', adjustments: '0.00', losses: '0.00', others: '0.00', surpluses: '0.00' }
    await card(cycleWith({ total: '0.00', opening_value: '0.00', entries_value: '0.00', closing_value: '0.00', stock_value: '0.00', stock_cmv_percent: null, composition: none }))
    expect(wrapper!.find(`${STOCK} [data-part="ring-empty"]`).exists()).toBe(true)
    expect(wrapper!.find(`${STOCK} svg[viewBox="0 0 184 184"]`).exists()).toBe(false)
    expect(wrapper!.find('[data-part="stock-share"]').exists()).toBe(false)
    expect(wrapper!.find(`${COMPOSITION} [data-part="ring-track"]`).exists()).toBe(true)
  })

  it('has no stock ring for a CMV below zero, and keeps the values in the legend', async () => {
    // Stock-Count 34 · case 12
    await card(cycleWith({ total: '-30.00', stock_cmv_percent: '-3.0' }))
    expect(wrapper!.find(`${STOCK} [data-part="ring-empty"]`).exists()).toBe(true)
    expect(wrapper!.find('[data-part="stock-share"]').exists()).toBe(false)
    expect(legend(STOCK)[0]).toEqual(['cmv', 'CMV', 'R$ -30,00'])
  })

  it('takes the composition from the API and never from the parts of the cycle', async () => {
    // Stock-Count 34 · case 13 (Q1-B)
    const zeroed = { raw_counted: '0.00', semi_produced: '0.00', semi_out: '0.00', losses: '0.00', surpluses: '0.00', adjustments: '0.00', others: '0.00' }
    await card(cycleWith({ parts: zeroed }))
    expect(legend(COMPOSITION).map(([, , value]) => value)).toEqual(['R$ 678,70', 'R$ 81,80', 'R$ 12,00', 'R$ 3,20', '–'])
  })
})

describe('CycleCmvCard with the sales read (Stock-Count 61)', () => {
  it('has the CMV % between the equation and the rings, and the sales in the composition with their slice', async () => {
    await card(SOLD_CYCLE)
    expect(wrapper!.get('[data-part="sales-percent"]').text()).toBe('27,7%')
    expect(legend(COMPOSITION).find(([line]) => line === 'sales')).toEqual(['sales', 'Vendas', 'R$ 400,00'])
    expect(wrapper!.find(`${COMPOSITION} [data-line="sales"] dt span`).classes()).toContain('bg-indigo-500')
    expect(wrapper!.findAll(`${COMPOSITION} [data-part="ring-arc"]`).map((arc) => arc.attributes('data-arc'))).toEqual(['unexplained', 'sales', 'production', 'adjustments', 'losses'])
  })

  it('says why there is no CMV %, and keeps the sales as "–"', async () => {
    await card(UNSOLD_CYCLE)
    expect(wrapper!.get('[data-part="cycle-sales"]').text()).toContain('Sem CMV % neste ciclo')
    expect(wrapper!.get('[data-part="cycle-sales"]').text()).toContain('Faltam vendas de 24/11.')
    expect(legend(COMPOSITION).find(([line]) => line === 'sales')).toEqual(['sales', 'Vendas', '–'])
  })
})
