import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { postingDetail, previewItem, previewItems, RESALE_ITEM_ID } from '../fixtures'
import type { ConsumptionRow } from '../types'
import { toConsumptionRows } from '../utils'
import ConsumptionTable from './ConsumptionTable.vue'

let wrapper: VueWrapper | undefined

const resale = new Set([RESALE_ITEM_ID])
const mountTable = (rows: ConsumptionRow[]) => {
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(ConsumptionTable, { rows })) }, { attachTo: document.body })
  return wrapper
}

function onPhone(): void {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: query === '(max-width: 639px)',
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.unstubAllGlobals()
})

const rowOf = (name: string) => wrapper!.findAll('tbody tr').find((row) => row.text().includes(name))!
const headers = () => wrapper!.findAll('thead th').map((header) => header.text())
const names = () => wrapper!.findAll('tbody tr').map((row) => row.get('[data-part="name"]').text())
const kindSelect = () => wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por tipo')!

async function search(term: string) {
  await wrapper!.get('input[type="search"]').setValue(term)
  await flushPromises()
}

async function filterKind(kind: string | null) {
  kindSelect().vm.$emit('update:modelValue', kind)
  await flushPromises()
}

describe('ConsumptionTable', () => {
  it('orders by value then name and shows the share of the total', () => {
    // Sales 36 · case 08; Sales 21 · case 7 (no balance nor situation)
    mountTable(toConsumptionRows(previewItems(), resale))

    expect(headers()).toEqual(['Insumo', 'Esperado', 'Custo médio', 'Valor'])
    expect(names().slice(0, 4)).toEqual(['Camarão limpo', 'Queijo muçarela', 'Frango (peito)', 'Farinha de trigo'])
    const chicken = rowOf('Frango (peito)')
    expect(chicken.get('[data-part="subtitle"]').text()).toBe('Proteínas · comprado')
    expect(chicken.get('[data-part="expected"]').text()).toBe('8,7 kg')
    expect(chicken.get('[data-part="unit-cost"]').text()).toBe('R$ 25,00 / kg')
    expect(chicken.get('[data-part="value"]').text()).toBe('R$ 217,50')
    // 217,50 of the 1.192,90 of the whole list
    expect(chicken.get('[data-part="share"]').text()).toBe('18,2% do total')
    expect(rowOf('Molho da casa').get('[data-part="subtitle"]').text()).toBe('Produzido')
    expect(rowOf('Chopp claro 350 ml').get('[data-part="subtitle"]').text()).toBe('Bebidas · revenda')
    expect(wrapper!.text()).not.toMatch(/Saldo|Situação|divergência/)
  })

  it('breaks a tie of value by name and shows "—" when everything sums to zero', () => {
    // Sales 36 · case 08
    mountTable(
      toConsumptionRows([
        previewItem({ item_id: 'b', name: 'Sal', total_value: '0.00', unit_cost: '0.0000' }),
        previewItem({ item_id: 'a', name: 'Alho', total_value: '0.00', unit_cost: '0.0000' }),
      ]),
    )

    expect(names()).toEqual(['Alho', 'Sal'])
    expect(rowOf('Alho').get('[data-part="share"]').text()).toBe('—')
  })

  it('says "Sem custo" without an average cost in the review', () => {
    // Sales 36 · case 09
    mountTable(toConsumptionRows([previewItem({ unit_cost: null, total_value: '0.00' })]))

    const row = rowOf('Frango (peito)')
    expect(row.get('[data-part="unit-cost"]').text()).toBe('—')
    expect(row.get('[data-part="value"]').text()).toBe('Sem custo')
    expect(row.find('[data-part="share"]').exists()).toBe(false)
  })

  it('says "Sem custo" for a zero stored value and has no cost column in the posting', () => {
    // Sales 36 · cases 09 and 10
    const [first, ...rest] = postingDetail().items
    mountTable(toConsumptionRows([{ ...first!, total_value: '0.00' }, ...rest]))

    expect(headers()).toEqual(['Insumo', 'Esperado', 'Valor'])
    expect(rowOf('Frango (peito)').get('[data-part="value"]').text()).toBe('Sem custo')
    expect(rowOf('Camarão limpo').get('[data-part="value"]').text()).toBe('R$ 410,00')
    expect(wrapper!.text()).not.toContain('Custo médio')
    expect(rowOf('Chopp claro 350 ml').get('[data-part="subtitle"]').text()).toBe('Bebidas · revenda')
  })

  it('searches by name and filters by kind, in the client, from page 1', async () => {
    // Sales 36 · case 10; Sales 21 · case 7 (D5)
    mountTable(toConsumptionRows(previewItems(), resale))

    await search('molho')
    expect(names()).toEqual(['Molho da casa', 'Molho de tomate rústico'])

    await search('')
    expect(kindSelect().props('options').map((option: { label: string }) => option.label)).toEqual([
      'Todos os tipos',
      'Comprado',
      'Produzido',
      'Revenda',
    ])
    await filterKind('resale')
    expect(names()).toEqual(['Chopp claro 350 ml'])

    await filterKind('raw')
    expect(names()).not.toContain('Chopp claro 350 ml')
    expect(names()).not.toContain('Molho da casa')

    await search('inexistente')
    expect(wrapper!.text()).toContain('Nenhum insumo encontrado.')
  })

  it('shows twenty rows a page', () => {
    // Sales 36 §8.4
    const items = Array.from({ length: 21 }, (_, index) => previewItem({ item_id: `id-${index}`, name: `Insumo ${index}` }))
    mountTable(toConsumptionRows(items))

    expect(wrapper!.findAll('tbody tr')).toHaveLength(20)
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 20 de 21 insumos')
  })

  it('says so when nothing is expected', () => {
    mountTable([])

    expect(wrapper!.text()).toContain('Nenhum insumo no consumo esperado.')
  })

  it('shows every field on the card of a phone', () => {
    // Sales 36 · case 11
    onPhone()
    mountTable(toConsumptionRows([previewItem()]))

    const card = wrapper!.get('[data-part="card"]')
    expect(card.get('[data-part="name"]').text()).toBe('Frango (peito)')
    expect(card.get('[data-part="subtitle"]').text()).toBe('Proteínas · comprado')
    expect(card.get('[data-part="expected"]').text()).toBe('8,7 kg')
    expect(card.get('[data-part="unit-cost"]').text()).toBe('R$ 25,00 / kg')
    expect(card.get('[data-part="value"]').text()).toBe('R$ 217,50')
    expect(card.get('[data-part="share"]').text()).toBe('100,0% do total')
    expect(wrapper!.find('table').exists()).toBe(false)
  })
})
