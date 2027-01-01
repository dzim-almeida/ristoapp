import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseInput, BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { CYCLE_CT0041, REPORT, reportItem, SOLD_CYCLE } from '../test-support/fixtures'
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
    expect(wrapper!.get('[data-part="semi-tag"]').text()).toBe('Produzido')
    // No column of sales in this table: not explained, expected, estimated, losses
    expect(wrapper!.text()).not.toMatch(/Esperado|Não explicado|Estimado|Perda decl|vendas/)
    // Stock-Count 34 (Q4-A): the frame has no line under the table that ties the items to the cycle
    expect(wrapper!.find('[data-part="bridge"]').exists()).toBe(false)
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

  it('lists the counted items of a partial count without share or CMV: the saída and the valor only', async () => {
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
    expect(wrapper!.get('[data-part="semi-tag"]').text()).toBe('Produzido')
    expect(wrapper!.find('[data-part="bridge"]').exists()).toBe(false)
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

describe('ReportConsumptionTable with the sales read (Stock-Count 61 · case 17)', () => {
  const headers = () => wrapper!.findAll('thead th').map((node) => node.text())
  const expected = () => wrapper!.findAll('[data-part="expected"]').map((node) => node.text().replace(/\s+/g, ' '))
  const NOTHING = [reportItem({ expected: null, expected_value: null, sales_gaps: [] })]

  it('has no column while the sales are not read', async () => {
    await mountTable({ items: REPORT.items, cycle: CYCLE_CT0041 })
    expect(headers()).not.toContain('Esperado das vendas')
    wrapper!.unmount()
    await mountTable({ items: NOTHING, cycle: null })
    expect(headers()).not.toContain('Esperado das vendas')
  })

  it('shows what the sales expected, or why the item is not compared', async () => {
    await mountTable({ items: REPORT.items, cycle: SOLD_CYCLE })
    expect(headers()).toContain('Esperado das vendas')
    expect(expected()[0]).toBe('6 kg')
    expect(expected()).toContain('—faltam vendas de alguns dias')
  })

  it('reads it from the items in a count without a cycle, and in the phone card', async () => {
    mockScreenWidth(390)
    await mountTable({ items: [reportItem({ expected: null, sales_gaps: ['no_previous_count'] })], cycle: null })
    expect(expected()).toEqual(['— primeira contagem do insumo'])
  })
})
