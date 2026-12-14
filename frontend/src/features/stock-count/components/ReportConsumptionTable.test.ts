import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseInput, BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { CYCLE_CT0041, REPORT, reportItem } from '../test-support/fixtures'
import type { Cycle } from '../schemas/cmv.schema'
import type { ReportItem } from '../schemas/report.schema'
import { mockScreenWidth } from '../test-support/test-screen'
import ReportConsumptionTable from './ReportConsumptionTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
})

async function mountTable(props: { items: ReportItem[]; cycle: Cycle | null }) {
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ReportConsumptionTable, props)) }, { attachTo: document.body })
  await flushPromises()
  return wrapper
}
const names = () => wrapper!.findAll('[data-part="item-name"]').map((node) => node.text())

describe('ReportConsumptionTable (the "Consumo por insumo" card, G01i-1)', () => {
  it('lists what left each item, its value and its share of the CMV of the cycle, the largest first', async () => {
    // Stock-Count 32 · case 13
    await mountTable({ items: REPORT.items, cycle: CYCLE_CT0041 })
    expect(names()).toEqual(['Filé mignon', 'Tomate italiano', 'Molho de Tomate Rústico', 'Alface americana', 'Manjericão'])
    const first = wrapper!.findAll('tbody tr')[0]!
    expect(first.get('[data-part="real"]').text()).toBe('9 kg')
    expect(first.get('[data-part="value"]').text()).toBe('R$ 540,00')
    expect(first.get('[data-part="share"]').text()).toBe('69,6%')
    expect(wrapper!.get('[data-part="semi-tag"]').text()).toBe('Semi')
    // No column of sales (147): not explained, expected, estimated, losses
    expect(wrapper!.text()).not.toMatch(/Esperado|Não explicado|Estimado|Perda decl|vendas/)
  })

  it('adds up to the cascade in the line of the bridge, with the terms that are not zero', async () => {
    // Stock-Count 32 · case 13
    await mountTable({ items: REPORT.items, cycle: CYCLE_CT0041 })
    expect(wrapper!.get('[data-part="bridge"]').text()).toBe(
      'Soma dos insumos R$ 837,30 − semi produzido R$ 76,80 + descartes e perdas R$ 3,20 + ajustes R$ 12,00 = CMV fechado R$ 775,70',
    )
    wrapper!.unmount()
    await mountTable({ items: REPORT.items, cycle: { ...CYCLE_CT0041, total: '770.70', parts: { ...CYCLE_CT0041.parts, surpluses: '10.00', others: '-5.00' } } })
    expect(wrapper!.get('[data-part="bridge"]').text()).toBe(
      'Soma dos insumos R$ 837,30 − semi produzido R$ 76,80 + descartes e perdas R$ 3,20 + ajustes R$ 12,00 − sobras R$ 10,00 − outros R$ 5,00 = CMV fechado R$ 770,70',
    )
  })

  it('searches by name, filters the type and orders by name', async () => {
    // Stock-Count 32 · case 13
    await mountTable({ items: REPORT.items, cycle: CYCLE_CT0041 })
    await wrapper!.getComponent(BaseInput).setValue('tom')
    expect(names()).toEqual(['Tomate italiano', 'Molho de Tomate Rústico'])
    await wrapper!.getComponent(BaseInput).setValue('')
    const [type, order] = wrapper!.findAllComponents(BaseSelect)
    type!.vm.$emit('update:modelValue', 'semi_prepared')
    await flushPromises()
    expect(names()).toEqual(['Molho de Tomate Rústico'])
    type!.vm.$emit('update:modelValue', null)
    order!.vm.$emit('update:modelValue', 'name')
    await flushPromises()
    expect(names()).toEqual(['Alface americana', 'Filé mignon', 'Manjericão', 'Molho de Tomate Rústico', 'Tomate italiano'])
  })

  it('shows "sem custo" for an item without average cost and keeps the share at zero', async () => {
    // Stock-Count 32 · case 13
    await mountTable({ items: [reportItem({ cost_missing: true, real_value: '0.00' })], cycle: CYCLE_CT0041 })
    expect(wrapper!.get('[data-part="value"]').text()).toBe('sem custo')
    expect(wrapper!.get('[data-part="share"]').text()).toBe('0%')
  })

  it('says there is no item, with and without a filter', async () => {
    // Stock-Count 32 · case 13
    await mountTable({ items: [], cycle: CYCLE_CT0041 })
    expect(wrapper!.text()).toContain('Nenhum insumo nesta contagem')
    wrapper!.unmount()
    await mountTable({ items: REPORT.items, cycle: CYCLE_CT0041 })
    await wrapper!.getComponent(BaseInput).setValue('zzz')
    expect(wrapper!.text()).toContain('Nenhum insumo encontrado')
  })

  it('lists the counted items of a partial count without share, bridge or CMV: the saída and the valor only', async () => {
    // Stock-Count 32 · case 13 (§10.7; G02n, approved 2026-12-07)
    await mountTable({ items: REPORT.items, cycle: null })
    expect(wrapper!.get('#report-consumption-title').text()).toBe('Consumo dos itens contados')
    expect(wrapper!.get('[data-part="report-consumption"] > header p').text()).toBe(
      'Quanto saiu de cada item contado desde a medição anterior. Valor = quantidade que saiu × custo médio. Não é o CMV do ciclo.',
    )
    expect(names()).toEqual(['Filé mignon', 'Tomate italiano', 'Molho de Tomate Rústico', 'Alface americana', 'Manjericão'])
    const first = wrapper!.findAll('tbody tr')[0]!
    expect(first.get('[data-part="real"]').text()).toBe('9 kg')
    expect(first.get('[data-part="value"]').text()).toBe('R$ 540,00')
    expect(wrapper!.findAll('[data-part="share"]')).toHaveLength(0)
    expect(wrapper!.text()).not.toMatch(/% do CMV/)
    expect(wrapper!.find('[data-part="bridge"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="partial-footer"]').text()).toBe('Itens que não foram contados nesta contagem não aparecem aqui.')
  })

  it('turns each item into a card on a phone, with the value on top and the output and the share under it', async () => {
    // Responsive review 2026-12-14: the "% do CMV" column was cut off and the value broke into two lines
    mockScreenWidth(390)
    await mountTable({ items: REPORT.items, cycle: CYCLE_CT0041 })

    const cards = wrapper!.findAll('[data-part="card"]')
    expect(wrapper!.find('table').exists()).toBe(false)
    expect(cards).toHaveLength(5)
    expect(names()).toEqual(['Filé mignon', 'Tomate italiano', 'Molho de Tomate Rústico', 'Alface americana', 'Manjericão'])
    expect(cards[0]!.get('[data-part="real"]').text()).toBe('9 kg')
    expect(cards[0]!.get('[data-part="value"]').text()).toBe('R$ 540,00')
    expect(cards[0]!.get('[data-part="share"]').text()).toBe('69,6%')
    expect(wrapper!.get('[data-part="semi-tag"]').text()).toBe('Semi')
    expect(wrapper!.find('[data-part="bridge"]').exists()).toBe(true)
  })

  it('has no share on a phone when the count closes no cycle', async () => {
    // Responsive review 2026-12-14 (G02n)
    mockScreenWidth(390)
    await mountTable({ items: REPORT.items, cycle: null })

    expect(wrapper!.findAll('[data-part="card"]')).toHaveLength(5)
    expect(wrapper!.find('[data-part="share"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="partial-footer"]').exists()).toBe(true)
  })
})
