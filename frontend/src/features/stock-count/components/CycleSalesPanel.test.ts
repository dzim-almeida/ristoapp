import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { RESULT_ROUTE_NAME } from '../constants'
import type { Cycle, CycleSales } from '../schemas/cmv.schema'
import { CT0036_END, CT0041_END, CYCLE_SALES, SOLD_CYCLE, UNSOLD_CYCLE } from '../test-support/fixtures'
import CycleSalesPanel from './CycleSalesPanel.vue'

let wrapper: VueWrapper | undefined
afterEach(() => wrapper?.unmount())

const POSTING = { id: '0f0e0d0c-0b0a-4908-8706-050403020100', code: 'VD-2026-004', period_start: '2026-11-27', period_end: '2026-12-02' }

async function panel(cycle: Cycle, withSalesRoutes = true) {
  const empty = { render: () => null }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: empty },
      { path: '/contagem/execucoes/:executionId/resultado', name: RESULT_ROUTE_NAME, component: empty },
      ...(withSalesRoutes
        ? [
            { path: '/vendas', name: 'vendas-historico', component: empty },
            { path: '/vendas/novo', name: 'vendas-novo', component: empty },
            { path: '/vendas/:postingId', name: 'vendas-lancamento', component: empty },
          ]
        : []),
    ],
  })
  await router.push('/')
  wrapper?.unmount()
  wrapper = mount(CycleSalesPanel, { props: { cycle, sales: cycle.sales! }, global: { plugins: [router] } })
  await flushPromises()
  return router
}

const failing = (sales: Partial<CycleSales>): Cycle => ({ ...UNSOLD_CYCLE, sales: { ...CYCLE_SALES, covered_percent: null, ...sales } })
const text = (part: string) => wrapper!.get(`[data-part="${part}"]`).text().replace(/\s+/g, ' ')
const reasons = () => wrapper!.findAll('[data-part="sales-reason"] > p:first-child').map((node) => node.text().replace(/\s+/g, ' '))
const links = () => wrapper!.findAll('a').map((node) => [node.text(), node.attributes('href')])

describe('CycleSalesPanel (Stock-Count 61 · cases 13 and 14)', () => {
  it('shows the CMV %, the revenue and how much of it has a recipe, with the days of the sales', async () => {
    await panel(SOLD_CYCLE)
    expect([text('sales-percent'), text('sales-revenue'), text('sales-covered')]).toEqual(['27,7%', 'R$ 2.800,00', '92%'])
    expect(text('sales-period')).toBe('Vendas de 23/11 a 29/11/2026.')
    expect(text('sales-uncovered')).toBe('O restante vem de produtos sem ficha ou em Ignorar. Eles entram no faturamento, mas não no consumo esperado.')
    expect(wrapper!.find('[data-part="sales-reason"]').exists()).toBe(false)
  })

  it('names the covered part as in Vendas', async () => {
    // Stock-Count 64 · case 03
    await panel(SOLD_CYCLE)
    const term = wrapper!.get('[data-part="sales-covered"]').element.previousElementSibling!
    expect(term.textContent!.trim()).toBe('Faturamento com ficha ou revenda')
    // The longer label wraps inside its card: never truncated
    expect(term.className).not.toContain('truncate')
  })

  it('has no sentence about the rest with everything covered', async () => {
    await panel({ ...SOLD_CYCLE, sales: { ...CYCLE_SALES, covered_percent: '100.0' } })
    expect(text('sales-covered')).toBe('100%')
    expect(wrapper!.find('[data-part="sales-uncovered"]').exists()).toBe(false)
  })

  it('gives each reason with the way to solve it', async () => {
    const router = await panel(
      failing({
        start: '2026-11-23',
        end: '2026-11-29',
        reasons: ['empty_window', 'crossing_posting', 'missing_days'],
        crossing_postings: [POSTING],
        missing_days: [{ start: '2026-11-24', end: '2026-11-24' }],
      }),
    )
    expect(wrapper!.text()).toContain('Sem CMV % neste ciclo')
    expect(wrapper!.text()).not.toMatch(/Faturamento|R\$/)
    expect(reasons()).toEqual([
      'Não há nenhum dia de venda entre os dois fechamentos.',
      'O lançamento VD-2026-004 (27/11 a 02/12/2026) atravessa o fechamento. Lance as vendas em períodos que terminem no dia 29/11/2026.',
      'Faltam vendas de 24/11.',
    ])
    expect(links()).toEqual([
      ['Conferir o dia', `/contagem/execucoes/${CT0041_END.execution.id}/resultado`],
      ['VD-2026-004', `/vendas/${POSTING.id}`],
      ['Lançar vendas', '/vendas/novo'],
      ['Marcar dia sem vendas', '/vendas?abrir=dias-sem-vendas'],
    ])
    await wrapper!.findAll('a').at(0)!.trigger('click')
    await flushPromises()
    expect(router.options.history.state.action).toBeUndefined()
  })

  it('takes "Confirmar o dia" to the result of each closing, asking it to open the dialog', async () => {
    const router = await panel(failing({ start: null, end: null, reasons: ['sales_day_unconfirmed'], unconfirmed_closings: [CT0036_END.execution, CT0041_END.execution] }))
    expect(links()).toEqual([
      ['Confirmar o dia de CT-0036', `/contagem/execucoes/${CT0036_END.execution.id}/resultado`],
      ['Confirmar o dia de CT-0041', `/contagem/execucoes/${CT0041_END.execution.id}/resultado`],
    ])
    await wrapper!.findAll('a').at(0)!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.params.executionId).toBe(CT0036_END.execution.id)
    expect(router.options.history.state.action).toBe('sales-day')
  })

  it('shows five postings and how many are left', async () => {
    const many = Array.from({ length: 7 }, (_, index) => ({ ...POSTING, id: `p-${index}`, code: `VD-2026-10${index}` }))
    await panel(failing({ reasons: ['missing_value'], postings_without_value: many }))
    expect(reasons()).toHaveLength(6)
    expect(reasons()[5]).toBe('e mais 2')
    expect(wrapper!.findAll('[data-part="sales-posting"]')).toHaveLength(5)
  })

  it('keeps the text without link when the sales routes do not exist', async () => {
    await panel(failing({ reasons: ['missing_days', 'missing_value'], missing_days: [{ start: '2026-11-24', end: '2026-11-24' }], postings_without_value: [POSTING] }), false)
    expect(reasons()).toEqual(['Faltam vendas de 24/11.', 'VD-2026-004 não tem valor de venda. Cancele e lance de novo com o valor.'])
    expect(links()).toEqual([])
  })
})
