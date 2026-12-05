import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseDateRangePicker, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { NEW_SALES_ROUTE_NAME } from '../constants'
import { CMV_ESTIMATED, CMV_EXACT, CMV_PRORATED } from '../fixtures'
import { testRouter } from '../test-utils'
import CmvDayChart from './CmvDayChart.vue'
import CmvDaysTable from './CmvDaysTable.vue'
import CmvPeriodPicker from './CmvPeriodPicker.vue'
import CmvSealNotice from './CmvSealNotice.vue'
import CmvSummaryCards from './CmvSummaryCards.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountWith(component: unknown, props: Record<string, unknown>, withSales = false) {
  const router = testRouter()
  if (withSales) router.addRoute({ path: '/vendas/novo', name: NEW_SALES_ROUTE_NAME, component: { render: () => null } })
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(component as never, props)) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return wrapper
}
const text = (part: string) => wrapper!.get(`[data-part="${part}"]`).text()

describe('CmvSummaryCards', () => {
  it('shows the three seals with their captions', async () => {
    // Stock-Count 24 · case 5
    await mountWith(CmvSummaryCards, { cmv: CMV_EXACT })
    expect(text('cmv-total')).toBe('R$ 763,70')
    expect(text('cmv-seal')).toBe('Exato')
    expect(text('cmv-seal-caption')).toBe('As duas pontas são contagens completas.')
    expect(text('cmv-percent')).toBe('31,1%')
    expect(text('cmv-revenue')).toBe('R$ 2.455,60 em 7 dias de vendas')
    expect(text('cmv-inexact')).toBe('0 de 7')
    expect(text('cmv-inexact-value')).toBe('R$ 0,00')
    wrapper!.unmount()
    await mountWith(CmvSummaryCards, { cmv: CMV_PRORATED })
    expect(text('cmv-seal')).toBe('Rateado')
    expect(text('cmv-seal-caption')).toBe('Uma ponta cai dentro de uma semana já fechada.')
    expect(text('cmv-inexact')).toBe('1 de 8')
  })

  it('has no share of the revenue without sales, with "Lançar vendas"', async () => {
    // Stock-Count 24 · case 5
    await mountWith(CmvSummaryCards, { cmv: CMV_ESTIMATED }, true)
    expect(text('cmv-seal')).toBe('Estimado')
    expect(text('cmv-seal-caption')).toBe('Até 01/12. Muda quando a próxima contagem fechar.')
    expect(text('cmv-percent')).toBe('—')
    expect(text('cmv-revenue')).toContain('sem faturamento para comparar')
    expect(text('post-sales')).toBe('Lançar vendas')
  })
})

describe('CmvSealNotice', () => {
  it('tells the prorated and the estimated days with their values', async () => {
    // Stock-Count 24 · case 6
    await mountWith(CmvSealNotice, { cmv: CMV_PRORATED })
    expect(text('notice-prorated')).toContain('Rateado: 1 dia não é exato (R$ 50,00)')
    expect(text('notice-prorated')).toContain('O dia 30/11 vem de uma semana que começou em 30/11.')
    expect(wrapper!.find('[data-part="notice-estimated"]').exists()).toBe(false)
    wrapper!.unmount()
    await mountWith(CmvSealNotice, { cmv: CMV_ESTIMATED })
    expect(text('notice-estimated')).toContain('Estimado: 2 dias depois da última contagem completa (R$ 100,00)')
    expect(text('notice-estimated')).toContain('30/11 e 01/12 usam a parte conhecida de cada dia')
    expect(text('see-counts')).toBe('Ver contagens')
  })
})

describe('CmvDayChart', () => {
  it('stacks the known part under the rest, dashes the estimated and draws no bar on a day without CMV', async () => {
    // Stock-Count 24 · case 7
    await mountWith(CmvDayChart, { cmv: CMV_ESTIMATED })
    const bars = wrapper!.findAll('[data-part="cmv-bar"]')
    expect(wrapper!.findAll('[data-part="cmv-bar-slot"]')).toHaveLength(11)
    expect(bars).toHaveLength(9)
    expect(bars.map((bar) => bar.attributes('data-status')).slice(-2)).toEqual(['estimated', 'estimated'])
    expect(bars.at(-1)!.classes()).toContain('border-dashed')
    // Wednesday: 32,00 known of 119,81
    expect(bars[2]!.get('[data-part="cmv-bar-known"]').attributes('style')).toContain('height: 26.7')
    expect(text('cmv-bar-top')).toBe('R$ 175,61')
    expect(wrapper!.get('[role="img"]').attributes('aria-label')).toBe('CMV por dia; total do período R$ 863,70')
  })
})

describe('CmvDaysTable', () => {
  it('lists the days with a CMV and their seals', async () => {
    // Stock-Count 24 · case 8
    await mountWith(CmvDaysTable, { days: CMV_ESTIMATED.days })
    expect(wrapper!.findAll('[data-part="cmv-day"]').map((day) => day.text())).toEqual(['Seg 23', 'Ter 24', 'Qua 25', 'Qui 26', 'Sex 27', 'Sáb 28', 'Dom 29', 'Seg 30', 'Ter 01'])
    expect(wrapper!.findAll('tbody tr')[2]!.text()).toContain('R$ 32,00')
    expect(wrapper!.findAll('tbody tr')[2]!.get('[data-part="cmv-day-rest"]').text()).toBe('R$ 87,81')
    expect(wrapper!.findAll('[data-part="cmv-day-seal"]').map((seal) => seal.text())).toEqual([
      'Rateado', 'Rateado', 'Parte conhecida', 'Rateado', 'Rateado', 'Rateado', 'Rateado', 'Estimado', 'Estimado',
    ])
  })
})

describe('CmvPeriodPicker', () => {
  const TODAY = '2026-12-04'
  const changes: unknown[] = []
  const picker = (filters: Record<string, string>) => mountWith(CmvPeriodPicker, { filters, today: TODAY, onChange: (next: unknown) => changes.push(next) })

  it('moves between periods, but not past today, and keeps the day when the mode changes', async () => {
    // Stock-Count 24 · case 9
    changes.length = 0
    await picker({ mode: 'semana', start: '2026-11-30', end: '2026-12-06' })
    expect(text('period-label')).toBe('30/11 a 06/12/2026')
    expect(wrapper!.get('[data-part="period-next"]').attributes('aria-disabled')).toBe('true')
    await wrapper!.get('[data-part="period-previous"]').trigger('click')
    wrapper!.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'mes')
    expect(changes).toEqual([
      { mode: 'semana', start: '2026-11-23', end: '2026-11-29' },
      { mode: 'mes', start: '2026-12-01', end: '2026-12-31' },
    ])
  })

  it('refuses free dates of more than 366 days or after today', async () => {
    // Stock-Count 24 · case 9
    changes.length = 0
    await picker({ mode: 'livre', start: '2026-11-01', end: '2026-11-20' })
    const range = wrapper!.getComponent(BaseDateRangePicker)
    range.vm.$emit('update:modelValue', { start: '2025-11-01', end: '2026-11-20' })
    await flushPromises()
    expect(wrapper!.text()).toContain('O período pode ter até 366 dias.')
    range.vm.$emit('update:modelValue', { start: '2026-11-01', end: '2026-12-05' })
    await flushPromises()
    expect(wrapper!.text()).toContain('Escolha uma data até hoje.')
    range.vm.$emit('update:modelValue', { start: '2026-11-01', end: '2026-11-10' })
    await flushPromises()
    expect(changes).toEqual([{ mode: 'livre', start: '2026-11-01', end: '2026-11-10' }])
  })
})
