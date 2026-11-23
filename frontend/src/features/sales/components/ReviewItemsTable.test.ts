import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { previewItem, previewItems } from '../fixtures'
import ReviewItemsTable from './ReviewItemsTable.vue'

const mountTable = (items: ReturnType<typeof previewItems>) =>
  mount({ render: () => h(BaseTooltipProvider, () => h(ReviewItemsTable, { items })) }, { attachTo: document.body })

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

const rowOf = (name: string) => wrapper!.findAll('tbody tr').find((row) => row.text().includes(name))!

describe('ReviewItemsTable', () => {
  it('opens on all the items, problems first, and counts both tabs', async () => {
    // Sales 14 · case 10 (revision: all the items first, user review 2026-11-20)
    const items = [
      ...Array.from({ length: 3 }, (_, index) => previewItem({ item_id: `00000000-0000-4000-8000-00000000000${index}`, name: `Divergente ${index}` })),
      ...Array.from({ length: 5 }, (_, index) =>
        previewItem({ item_id: `00000000-0000-4000-8000-00000000001${index}`, name: `Baixo ${index}`, shortfall: '0.000', reason: null }),
      ),
      ...Array.from({ length: 40 }, (_, index) =>
        previewItem({ item_id: `00000000-0000-4000-8000-0000000001${String(index).padStart(2, '0')}`, name: `Normal ${index}`, shortfall: '0.000', reason: null, below_minimum_after: false }),
      ),
    ]
    wrapper = mountTable(items)

    const radios = wrapper.findAll('[role="radio"]')
    expect(radios.map((radio) => radio.text())).toEqual(['Todos os insumos (48)', 'Só com problema (8)'])
    expect(radios[0]!.attributes('aria-checked')).toBe('true')
    expect(wrapper.get('[data-part="shown"]').text()).toBe('Exibindo 48 insumos')
    const names = wrapper.findAll('tbody tr').map((row) => row.text())
    expect(names.slice(0, 3).every((text) => text.includes('Divergente'))).toBe(true)
    expect(names[3]).toContain('Baixo 0')

    await radios[1]!.trigger('click')
    await flushPromises()
    expect(wrapper.findAll('tbody tr')).toHaveLength(6)
    expect(wrapper.text()).toContain('Página 1 de 2')
  })

  it('shows the rows of the frame', () => {
    // Sales 14 · case 11
    wrapper = mountTable(previewItems())

    const chicken = rowOf('Frango (peito)')
    expect(chicken.findAll('td').map((cell) => cell.text())).toEqual([
      'Frango (peito)Proteínas',
      '6,4 kg',
      '−8,7 kg',
      '0 kg',
      'R$ 217,50',
      'Divergênciafaltam 2,3 kg',
    ])
    const sauce = rowOf('Molho da casa')
    expect(sauce.get('[data-part="subtitle"]').text()).toBe('Semi-preparado · lote OP-2026-084 (vence 20/11)')
    expect(sauce.text()).toContain('Abaixo do mínimo')
    expect(sauce.text()).toContain('mínimo 2 L')
    const tomato = rowOf('Molho de tomate rústico')
    expect(tomato.get('[data-part="subtitle"]').text()).toBe('Semi-preparado · lote OP-2026-071 vencido')
    expect(tomato.text()).toContain('só havia lote vencido')
    expect(tomato.text()).toContain('R$ 0,00')
  })

  it('opens on all the items when there is no problem', () => {
    wrapper = mountTable([previewItems()[6]!])
    expect(wrapper.findAll('[role="radio"]')[0]!.attributes('aria-checked')).toBe('true')
    expect(wrapper.text()).toContain('Baixado')
  })
})
