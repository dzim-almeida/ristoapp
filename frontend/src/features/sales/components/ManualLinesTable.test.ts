import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { manualLine } from '../fixtures'
import type { ManualLine } from '../types'
import ManualLinesTable from './ManualLinesTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

const FRAME_LINES: ManualLine[] = [
  manualLine(),
  manualLine({ kind: 'resale_item', id: 'i1', name: 'Coca-Cola Zero 1 L', subtitle: 'Insumo · Bebidas', quantity: '10.000' }),
]

function mountTable(lines: ManualLine[]) {
  const events: { quantity: unknown[][]; remove: unknown[][] } = { quantity: [], remove: [] }
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(ManualLinesTable, {
            lines,
            'onUpdate:quantity': (...args: unknown[]) => events.quantity.push(args),
            onRemove: (...args: unknown[]) => events.remove.push(args),
          }),
        ),
    },
    { attachTo: document.body },
  )
  return events
}

describe('ManualLinesTable', () => {
  it('shows the columns, the badges and "un", removes a line and shows a wrong quantity under its field', async () => {
    // Sales 13 · case 10
    const events = mountTable([...FRAME_LINES, manualLine({ id: 'r2', name: 'Pizza Margherita G', quantity: '0' })])
    await flushPromises()

    expect(wrapper!.findAll('th').map((th) => th.text())).toEqual(['Item', 'Tipo', 'Quantidade vendida', 'Ações'])
    const rows = wrapper!.findAll('tbody tr')
    expect(rows[0]!.text()).toContain('Pizza de Calabresa G')
    expect(rows[0]!.text()).toContain('REC-014 · Pizzas')
    expect(rows[0]!.text()).toContain('PRATO')
    expect(rows[1]!.text()).toContain('REVENDA')
    expect(rows[0]!.get('[data-part="suffix"]').text()).toBe('un')
    expect((rows[0]!.get('input').element as HTMLInputElement).value).toBe('6,5')
    expect(rows[0]!.get('input').attributes('aria-label')).toBe('Quantidade vendida de Pizza de Calabresa G')

    await rows[1]!.get('button[aria-label="Remover Coca-Cola Zero 1 L"]').trigger('click')
    expect(events.remove).toEqual([['resale_item:i1']])

    expect(rows[0]!.find('[data-part="quantity-error"]').exists()).toBe(false)
    const error = rows[2]!.get('[data-part="quantity-error"]')
    expect(error.text()).toBe('A quantidade deve ser maior que zero.')
    expect(rows[2]!.get('input').attributes('aria-describedby')).toContain(error.attributes('id'))
  })

  it('says nothing was added yet', () => {
    // Sales 13 · case 11
    mountTable([])
    expect(wrapper!.text()).toContain('Nenhum item adicionado.')
    expect(wrapper!.text()).toContain('Pesquise acima e adicione os pratos e itens de revenda vendidos.')
  })
})
