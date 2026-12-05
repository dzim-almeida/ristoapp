import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { PARTIAL_REPORT, REPORT, reportItem } from '../fixtures'
import { salesGapText } from '../utils'
import { testRouter } from '../test-utils'
import ReportBandBadge from './ReportBandBadge.vue'
import ReportRawTable from './ReportRawTable.vue'
import ReportReturnsTable from './ReportReturnsTable.vue'
import ReportSemiTable from './ReportSemiTable.vue'
import ReportSummaryCards from './ReportSummaryCards.vue'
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
const RAW = REPORT.items.filter((item) => item.kind === 'raw')

describe('WeekCmvCascade', () => {
  it('shows the closed week as a cascade with the signs, the revenue and the check', async () => {
    // Stock-Count 21 · case 2
    await mountWith(WeekCmvCascade, { week: REPORT.week, completeness: 'complete', missingItems: 0, rawItems: 4 })
    expect(wrapper!.get('[data-part="week-seal"]').text()).toBe('Exato')
    expect(wrapper!.get('[data-part="week-period"]').text()).toBe('De 22/11 às 10:40 a 29/11 às 10:48, entre duas contagens completas.')
    expect(wrapper!.findAll('[data-part="cascade-line"]').map((line) => line.attributes('data-line'))).toEqual(['raw_counted', 'semi_produced', 'semi_out', 'discards', 'surpluses'])
    expect(texts('[data-part="cascade-value"]')).toEqual(['+ R$ 755,50', '− R$ 76,80', '+ R$ 81,80', '+ R$ 3,20', '+ R$ 0,00'])
    expect(wrapper!.get('[data-line="raw_counted"]').text()).toContain('4 insumos')
    // G-1 (2026-12-04): "molho e base" was the example of the frame, not a fact of every week
    expect(wrapper!.get('[data-line="semi_produced"]').text()).toContain('produção da semana')
    expect(wrapper!.text()).not.toContain('molho e base')
    expect(wrapper!.get('[data-part="week-total"]').text()).toBe('R$ 763,70')
    expect(wrapper!.get('[data-part="week-revenue"]').text()).toBe('31,1% do faturamento')
    expect(wrapper!.get('[data-part="cascade-check"]').text()).toBe('Confere: 840,50 − 76,80 = R$ 763,70')
  })

  it('adds "Outros" only when it is not zero, and tells the revenue without the share', async () => {
    // Stock-Count 21 · case 2
    await mountWith(WeekCmvCascade, { week: { ...REPORT.week!, others: '-5.00', total: '758.70', cmv_percent: null }, completeness: 'complete', missingItems: 0, rawItems: 4 })
    expect(wrapper!.get('[data-line="others"] [data-part="cascade-value"]').text()).toBe('− R$ 5,00')
    expect(wrapper!.get('[data-part="week-revenue"]').text()).toBe('faturamento de R$ 2.455,63')
    expect(wrapper!.get('[data-part="cascade-check"]').text()).toBe('Confere: 840,50 − 81,80 = R$ 758,70')
    wrapper!.unmount()
    await mountWith(WeekCmvCascade, { week: { ...REPORT.week!, revenue: null, cmv_percent: null }, completeness: 'complete', missingItems: 0, rawItems: 4 })
    expect(wrapper!.get('[data-part="week-revenue"]').text()).toBe('sem faturamento para comparar')
  })

  it('does not close a partial count, and has no CMV without a week', async () => {
    // Stock-Count 21 · case 3
    await mountWith(WeekCmvCascade, { week: PARTIAL_REPORT.week, completeness: 'partial', missingItems: 4, rawItems: 4 })
    expect(wrapper!.get('[data-part="week-seal"]').text()).toBe('Não fecha')
    expect(wrapper!.get('[data-part="week-partial"]').text()).toContain('Contagem parcial: faltam 4 insumos')
    expect(wrapper!.get('[data-part="week-partial"]').text()).toContain('O CMV da semana só fecha com a contagem completa.')
    expect(wrapper!.find('[data-part="cascade-line"]').exists()).toBe(false)
    wrapper!.unmount()
    await mountWith(WeekCmvCascade, { week: null, completeness: 'complete', missingItems: 0, rawItems: 4 })
    expect(wrapper!.get('[data-part="week-empty"]').text()).toContain('Ainda não há CMV')
    expect(wrapper!.find('[data-part="week-seal"]').exists()).toBe(false)
  })
})

describe('ReportSummaryCards', () => {
  it('adds up the shortages of the judged items, the losses, the semi without reading and the items not compared', async () => {
    // Stock-Count 21 · case 4; Stock-Count 30 · case 1
    await mountWith(ReportSummaryCards, { items: REPORT.items })
    // 150,00 + 3,20 + 6,40: the surplus of 12,00 does not offset them (the not judged one stays out)
    expect(wrapper!.get('[data-part="card-unexplained"]').text()).toBe('R$ 159,60')
    expect(wrapper!.get('[data-part="card-unexplained-caption"]').text()).toBe('3 insumos · sobras de R$ 12,00')
    expect(wrapper!.get('[data-part="card-losses"]').text()).toBe('R$ 54,50')
    expect(wrapper!.get('[data-part="card-losses-caption"]').text()).toBe('3 insumos')
    expect(wrapper!.get('[data-part="card-without-reading"]').text()).toBe('1 semi-preparado')
    expect(wrapper!.get('[data-part="card-not-compared"]').text()).toBe('1 insumo')
    expect(wrapper!.get('[data-part="card-not-compared-caption"]').text()).toBe('faltam vendas de alguns dias')
    expect(salesGapText('new_code')).toBe('sem vendas para comparar')
  })

  it('does not mention surpluses when there are only shortages', async () => {
    // Stock-Count 30 · case 2
    await mountWith(ReportSummaryCards, {
      items: [reportItem({ unexplained: '2.5', unexplained_value: '150.00' }), reportItem({ unexplained: '0.4', unexplained_value: '3.20' })],
    })

    expect(wrapper!.get('[data-part="card-unexplained"]').text()).toBe('R$ 153,20')
    expect(wrapper!.get('[data-part="card-unexplained-caption"]').text()).toBe('2 insumos')
  })

  it('shows zero and the surpluses when there are only surpluses', async () => {
    // Stock-Count 30 · case 3
    await mountWith(ReportSummaryCards, {
      items: [reportItem({ unexplained: '-0.3', unexplained_value: '-12.00' }), reportItem({ unexplained: '-1', unexplained_value: '-8.50' })],
    })

    expect(wrapper!.get('[data-part="card-unexplained"]').text()).toBe('R$ 0,00')
    expect(wrapper!.get('[data-part="card-unexplained-caption"]').text()).toBe('0 insumos · sobras de R$ 20,50')
  })

  it('leaves a not judged item out of the value, the count and the surpluses', async () => {
    // Stock-Count 30 · case 4
    await mountWith(ReportSummaryCards, {
      items: [
        reportItem({ unexplained: '1', unexplained_value: '10.00' }),
        reportItem({ judged: false, unexplained: '2', unexplained_value: '40.00' }),
        reportItem({ judged: false, unexplained: '-2', unexplained_value: '-30.00' }),
      ],
    })

    expect(wrapper!.get('[data-part="card-unexplained"]').text()).toBe('R$ 10,00')
    expect(wrapper!.get('[data-part="card-unexplained-caption"]').text()).toBe('1 insumo')
  })
})

describe('ReportRawTable', () => {
  const names = () => texts('[data-part="item-name"]')
  const SELECTS = { 'filter-use': 0, 'filter-band': 1, 'filter-order': 2 }
  const choose = async (part: keyof typeof SELECTS, label: string) => {
    const select = wrapper!.findAllComponents(BaseSelect)[SELECTS[part]]!
    const option = (select.props('options') as { value: string | null; label: string }[]).find((entry) => entry.label === label)!
    select.vm.$emit('update:modelValue', option.value)
    await flushPromises()
  }

  it('orders by the largest unexplained value and filters by class, band and name', async () => {
    // Stock-Count 21 · case 5
    await mountWith(ReportRawTable, { items: RAW })
    expect(names()).toEqual(['Filé mignon', 'Manjericão', 'Tomate italiano', 'Alface americana'])
    await choose('filter-order', 'Nome')
    expect(names()).toEqual(['Alface americana', 'Filé mignon', 'Manjericão', 'Tomate italiano'])
    await choose('filter-use', 'Só em sub-receita')
    expect(names()).toEqual(['Tomate italiano'])
    await choose('filter-use', 'Todas as classes')
    await choose('filter-band', 'Acima de 15%')
    expect(names()).toEqual(['Filé mignon'])
    await choose('filter-band', 'Todas as faixas')
    await wrapper!.get('input[type="search"]').setValue('alf')
    expect(names()).toEqual(['Alface americana'])
  })

  it('shows the columns of G01, "sem vendas para comparar", "—" for an item not judged and the loss above what left', async () => {
    // Stock-Count 21 · case 5
    await mountWith(ReportRawTable, { items: RAW })
    const row = (index: number) => wrapper!.findAll('tbody tr')[index]!
    expect(row(0).get('[data-part="item-use"]').text()).toBe('Uso direto em prato')
    expect(row(0).get('[data-part="real"]').text()).toBe('9 kg')
    expect(row(0).get('[data-part="real-value"]').text()).toBe('R$ 540,00')
    expect(row(0).get('[data-part="unexplained"]').text()).toBe('2,5 kg')
    expect(row(0).get('[data-part="band"]').text()).toBe('27,8%')
    expect(row(1).get('[data-part="losses-above"]').text()).toBe('Perda declarada maior que a saída')
    expect(row(3).get('[data-part="expected"]').text()).toBe('sem vendas para comparar')
    expect(row(3).get('[data-part="unexplained"]').text()).toBe('—')
    expect(row(3).find('[data-part="first-measure"]').exists()).toBe(true)
    expect(texts('[data-part="band-legend"] [data-part="band"]')).toEqual(['até 5%', 'até 15%', 'acima de 15%'])
    wrapper!.unmount()
    await mountWith(ReportRawTable, { items: [reportItem({ cost_missing: true })] })
    expect(wrapper!.get('[data-part="real-value"]').text()).toBe('sem custo')
  })
})

describe('ReportBandBadge', () => {
  it('has the three tones', async () => {
    // Stock-Count 21 · case 6
    const badge = (band: string) => mount(ReportBandBadge, { props: { band: band as never, percent: '4.04' } })
    expect(['green', 'amber', 'red'].map((band) => badge(band).get('[data-part="band"]').attributes('data-band'))).toEqual(['green', 'amber', 'red'])
    expect(badge('green').text()).toBe('4%')
    expect(badge('green').html()).not.toBe(badge('red').html())
  })
})

describe('ReportSemiTable', () => {
  it('shows what was read, without reading, discarded, estimated, expected and the unexplained', async () => {
    // Stock-Count 21 · case 7
    await mountWith(ReportSemiTable, { items: REPORT.items.filter((item) => item.kind === 'semi_prepared') })
    // F4 (2026-12-04): "Saiu" shows everything that left, the reads inside an OP too, so the unexplained adds up
    expect(wrapper!.findAll('thead th').map((th) => th.text())).toEqual(['Semi-preparado', 'Saiu', 'Lido', 'Sem leitura', 'Descartado', 'Estimado OPs', 'Esperado vendas', 'Não explicado', 'Ações'])
    expect(texts('[data-part="real"]')).toEqual(['4 kg'])
    expect(texts('[data-part="real-value"]')).toEqual(['R$ 51,20'])
    expect(texts('[data-part="read"]')).toEqual(['3,5 kg'])
    expect(texts('[data-part="without-reading"]')).toEqual(['0,5 kg'])
    expect(texts('[data-part="discarded"]')).toEqual(['0'])
    expect(texts('[data-part="estimated"]')).toEqual(['1 kg'])
    expect(texts('[data-part="expected"]')).toEqual(['2 kg'])
    expect(wrapper!.get('[data-part="band"]').text()).toBe('14,3%')
  })
})

describe('ReportReturnsTable', () => {
  it('lists the returns not found, and says when there is none', async () => {
    // Stock-Count 21 · case 8
    await mountWith(ReportReturnsTable, { returns: REPORT.returns_not_found, units: { '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d44': 'kg' } })
    expect(texts('[data-part="person"]')).toEqual(['João Ferreira'])
    expect(texts('[data-part="return-item"]')).toEqual(['Molho de Tomate Rústico'])
    expect(texts('[data-part="return-labels"]')).toEqual(['1'])
    expect(texts('[data-part="return-quantity"]')).toEqual(['0,5 kg'])
    wrapper!.unmount()
    await mountWith(ReportReturnsTable, { returns: [] })
    expect(wrapper!.get('[data-part="returns-empty"]').text()).toContain('Nenhuma devolução na semana.')
  })
})
