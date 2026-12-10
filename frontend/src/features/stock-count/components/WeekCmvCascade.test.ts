import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { REPORT } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import WeekCmvCascade from './WeekCmvCascade.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountWith(component: unknown, props: Record<string, unknown>) {
  const router = testRouter()
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(component as never, props)) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return wrapper
}
const texts = (selector: string) => wrapper!.findAll(selector).map((node) => node.text())

describe('WeekCmvCascade (the "CMV do ciclo" card, G01i-1)', () => {
  const closed = { cycle: REPORT.cycle, status: 'closed', rawItems: 4 }

  it('shows the closed cycle: the equation, the bar of the stock value and the composition in three sections', async () => {
    // Stock-Count 32 · case 13 (G01i-1)
    await mountWith(WeekCmvCascade, closed)
    expect(wrapper!.get('h2').text()).toBe('CMV do ciclo')
    expect(wrapper!.get('[data-part="cycle-seal"]').text()).toBe('CMV fechado')
    expect(wrapper!.get('[data-part="cycle-period"]').text()).toBe('De 22/11 às 22:40 a 29/11 às 22:48, entre duas contagens completas.')
    expect(texts('[data-part="eq-value"]')).toEqual(['R$ 927,70', 'R$ 80,00', 'R$ 232,00', 'R$ 775,70'])
    expect(wrapper!.get('[data-part="stock-total"]').text()).toBe('R$ 1.007,70 = saldo inicial + compras')
    expect(wrapper!.get('[data-part="bar-spent"]').text()).toBe('Gasto no ciclo (CMV)R$ 775,70 · 77,0%')
    expect(wrapper!.get('[data-part="bar-stock"]').text()).toBe('Em estoque (saldo final)R$ 232,00 · 23,0%')
    expect(texts('[data-part="section-subtotal"]')).toEqual(['+ R$ 837,30', '+ R$ 15,20', '− R$ 76,80'])
    expect(wrapper!.findAll('[data-part="cascade-line"]').map((line) => line.attributes('data-line'))).toEqual(['raw_counted', 'semi_out', 'losses', 'adjustments', 'semi_produced', 'surpluses'])
    expect(texts('[data-part="cascade-value"]')).toEqual(['+ R$ 755,50', '+ R$ 81,80', '+ R$ 3,20', '+ R$ 12,00', '− R$ 76,80', '− R$ 0,00'])
    expect(wrapper!.get('[data-line="raw_counted"]').text()).toContain('4 insumos')
    expect(wrapper!.get('[data-part="cascade-total"]').text()).toContain('R$ 775,70')
  })

  it('has no seal of exactness, no revenue and no share of the revenue (decisions 146 and 147)', async () => {
    // Stock-Count 32 · case 13
    await mountWith(WeekCmvCascade, closed)
    expect(wrapper!.text()).not.toMatch(/Exato|faturamento|Confere|semana/)
  })

  it('adds "Outros" only when it is not zero, with the sign it has in the total', async () => {
    // Stock-Count 32 · case 13
    await mountWith(WeekCmvCascade, { ...closed, cycle: { ...REPORT.cycle!, total: '770.70', parts: { ...REPORT.cycle!.parts, others: '-5.00' } } })
    expect(wrapper!.get('[data-line="others"] [data-part="cascade-value"]').text()).toBe('− R$ 5,00')
  })

  it('explains the average cost only in a cycle with a partial count (D3)', async () => {
    // Stock-Count 32 · case 09 and 13
    await mountWith(WeekCmvCascade, closed)
    expect(wrapper!.find('[data-part="cycle-partial-note"]').exists()).toBe(false)
    wrapper!.unmount()
    await mountWith(WeekCmvCascade, { ...closed, cycle: { ...REPORT.cycle!, partial_counts: 1 } })
    expect(wrapper!.get('[data-part="cycle-partial-note"]').text()).toContain('Uma contagem parcial no meio do ciclo pode mudar o custo médio')
  })

  it('does not draw the bar when the cycle had no value in stock', async () => {
    // Stock-Count 32 · case 13
    await mountWith(WeekCmvCascade, { ...closed, cycle: { ...REPORT.cycle!, opening_value: '0.00', entries_value: '0.00', closing_value: '0.00', total: '0.00', parts: { ...REPORT.cycle!.parts, raw_counted: '0.00', semi_produced: '0.00', semi_out: '0.00', losses: '0.00', adjustments: '0.00' } } })
    expect(wrapper!.find('[data-part="bar-spent"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="cascade-total"]').text()).toContain('R$ 0,00')
  })

  it('says why a count has no CMV of the cycle, with the texts of the spec and no value', async () => {
    // Stock-Count 32 · case 13 (§10.7)
    const messages = {
      not_a_closing: 'Contagem parcial: não fecha ciclo. O CMV só fecha com uma contagem completa.',
      first_closing: 'Primeiro fechamento: o CMV começa no próximo.',
      incomplete: 'Ciclo incompleto: faltam insumos sem medição.',
    } as const
    for (const [status, message] of Object.entries(messages)) {
      await mountWith(WeekCmvCascade, { cycle: null, status, rawItems: 4 })
      expect(wrapper!.get('[data-part="cycle-status"]').text()).toBe(message)
      expect(wrapper!.find('[data-part="cascade-line"]').exists()).toBe(false)
      expect(wrapper!.find('[data-part="eq-value"]').exists()).toBe(false)
      expect(wrapper!.text()).not.toMatch(/R\$/)
      wrapper!.unmount()
    }
  })
})
