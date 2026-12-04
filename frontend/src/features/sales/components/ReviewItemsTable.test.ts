import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { previewItem, previewItems, RESALE_ITEM_ID } from '../fixtures'
import type { PreviewItem } from '../types'
import ReviewItemsTable from './ReviewItemsTable.vue'

let wrapper: VueWrapper | undefined

const mountTable = (items: PreviewItem[], resaleIds: Set<string> = new Set([RESALE_ITEM_ID])) => {
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ReviewItemsTable, { items, resaleIds })) }, { attachTo: document.body })
  return wrapper
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

const rowOf = (name: string) => wrapper!.findAll('tbody tr').find((row) => row.text().includes(name))!
const headers = () => wrapper!.findAll('thead th').map((header) => header.text())
const names = () => wrapper!.findAll('tbody tr').map((row) => row.get('[data-part="name"]').text())

async function search(term: string) {
  const input = wrapper!.get('input[type="search"]')
  await input.setValue(term)
  await flushPromises()
}

describe('ReviewItemsTable', () => {
  it('shows the columns and rows of the frame K02, with no balance nor situation', () => {
    // Sales 21 · case 7
    mountTable(previewItems())

    expect(headers()).toEqual(['Insumo', 'Esperado', 'Custo médio', 'Valor'])
    const chicken = rowOf('Frango (peito)')
    expect(chicken.get('[data-part="subtitle"]').text()).toBe('Proteínas · bruto')
    expect(chicken.get('[data-part="expected"]').text()).toBe('8,7 kg')
    expect(chicken.get('[data-part="unit-cost"]').text()).toBe('R$ 25,00/kg')
    expect(chicken.get('[data-part="value"]').text()).toBe('R$ 217,50')
    expect(rowOf('Molho da casa').get('[data-part="subtitle"]').text()).toBe('Semi-preparado')
    expect(rowOf('Chopp claro 350 ml').get('[data-part="subtitle"]').text()).toBe('Bebidas · revenda')
    expect(wrapper!.text()).not.toMatch(/Saldo|Situação|divergência/)
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 6 de 8 insumos')
  })

  it('shows "—" without an average cost', async () => {
    // Sales 21 §9
    mountTable([previewItem({ unit_cost: null })])

    expect(rowOf('Frango (peito)').get('[data-part="unit-cost"]').text()).toBe('—')
  })

  it('searches by name and filters by kind, in the client, from page 1', async () => {
    // Sales 21 · case 7 (D5)
    mountTable(previewItems())

    await search('molho')
    expect(names()).toEqual(['Molho da casa', 'Molho de tomate rústico'])

    await search('')
    const kind = wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por tipo')!
    expect(kind.props('options').map((option: { label: string }) => option.label)).toEqual(['Todos os tipos', 'Bruto', 'Semi-preparado', 'Revenda'])
    kind.vm.$emit('update:modelValue', 'resale')
    await flushPromises()
    expect(names()).toEqual(['Chopp claro 350 ml'])

    kind.vm.$emit('update:modelValue', 'raw')
    await flushPromises()
    expect(names()).not.toContain('Chopp claro 350 ml')
    expect(names()).not.toContain('Molho da casa')

    await search('inexistente')
    expect(wrapper!.text()).toContain('Nenhum insumo encontrado.')
  })
})
