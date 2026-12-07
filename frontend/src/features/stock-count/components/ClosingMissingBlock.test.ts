import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ClosingMissingBlock from './ClosingMissingBlock.vue'

const MISSING = [
  { id: '5b1c2d3e-4f5a-4b6c-8d7e-9f0a1b2c3d4e', name: 'Azeite extra virgem' },
  { id: '6c2d3e4f-5a6b-4c7d-9e8f-0a1b2c3d4e5f', name: 'Sal grosso' },
]

describe('ClosingMissingBlock', () => {
  it('shows nothing when every item of the closing was measured (Stock-Count 32 §10.2)', () => {
    const wrapper = mount(ClosingMissingBlock, { props: { items: [] } })
    expect(wrapper.find('[data-part="closing-missing"]').exists()).toBe(false)
  })

  it('lists the items without a measurement and says the cycle stays incomplete until a late count (case 03)', () => {
    const wrapper = mount(ClosingMissingBlock, { props: { items: MISSING } })
    const block = wrapper.get('[data-part="closing-missing"]')
    expect(block.text()).toContain('Sem medição no fechamento')
    expect(block.text()).toContain('Estes insumos ficaram sem medição. O ciclo fica incompleto até uma contagem tardia, depois de validar.')
    expect(block.findAll('li').map((li) => li.text())).toEqual(['Azeite extra virgem', 'Sal grosso'])
  })

  it('stays a notice: it emits nothing and blocks nothing (decision 145)', () => {
    const wrapper = mount(ClosingMissingBlock, { props: { items: MISSING } })
    expect(wrapper.emitted()).toEqual({})
    expect(wrapper.get('[data-part="closing-missing"]').attributes('role')).toBe('status')
  })
})
