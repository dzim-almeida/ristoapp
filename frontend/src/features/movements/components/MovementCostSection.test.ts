import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h, nextTick, ref } from 'vue'

import { movementItem } from '../fixtures'
import type { CostMode, Direction, MovementKind } from '../schemas/movement-form.schema'
import type { MovementItem, Unit } from '../types'
import MovementCostSection from './MovementCostSection.vue'

interface Setup {
  kind?: MovementKind
  direction?: Direction
  item?: MovementItem
  unit?: Unit
  quantity?: string | null
  cost?: string | null
}

function mountSection(setup: Setup) {
  const cost = ref<string | null>(setup.cost ?? null)
  const mode = ref<CostMode>('unit_price')
  const wrapper = mount({
    setup: () => () =>
      h(MovementCostSection, {
        kind: setup.kind ?? 'purchase',
        direction: setup.direction ?? 'increase',
        item: setup.item ?? movementItem(),
        unit: setup.unit ?? 'kg',
        quantity: setup.quantity ?? '15',
        costMode: mode.value,
        cost: cost.value,
        'onUpdate:cost': (value: string | null) => (cost.value = value),
        'onUpdate:costMode': (value: CostMode) => (mode.value = value),
      }),
  })
  return { wrapper, cost, mode, box: () => wrapper.get('[data-part="cost-box"]').text() }
}

describe('MovementCostSection', () => {
  it('totals a purchase by price and shows the price of a total', async () => {
    // Transactions 06 · case 11
    const { wrapper, cost, mode, box } = mountSection({ cost: '100.00' })
    expect(wrapper.get('[data-part="cost-total"]').text()).toBe('R$ 1.500,00')
    expect(box()).toContain('15 kg × R$ 100,00')

    wrapper.getComponent({ name: 'BaseSegmentedControl' }).vm.$emit('update:modelValue', 'total')
    await nextTick()
    expect(mode.value).toBe('total')
    expect(cost.value).toBeNull()

    cost.value = '1500.00'
    await nextTick()
    expect(box()).toBe('Preço por kg · R$ 100,00')
  })

  it('fills the increase adjustment with the average cost in the chosen unit', async () => {
    // Transactions 06 · case 12
    const { wrapper, cost } = mountSection({ kind: 'stock_adjustment', unit: 'g', quantity: '2000' })
    await nextTick()

    expect(cost.value).toBe('0.0899')
    expect((wrapper.get('input[name="cost"]').element as HTMLInputElement).value).toBe('0,0899')
  })

  it('warns about a price far from the last purchase', async () => {
    // Transactions 06 · case 13
    const { wrapper } = mountSection({ cost: '899.00' })
    expect(wrapper.get('[data-part="price-warning"]').text()).toBe(
      'Preço 900% acima da última compra (R$ 89,90 / kg). Confira antes de confirmar.',
    )

    const without = mountSection({ cost: '899.00', item: movementItem({ last_purchase_cost: null }) })
    expect(without.wrapper.find('[data-part="price-warning"]').exists()).toBe(false)
  })

  it('shows the outgoing value by the average cost', () => {
    // Transactions 06 · case 14
    const { box } = mountSection({ kind: 'production_use', quantity: '10' })

    expect(box()).toContain('Valor da saída')
    expect(box()).toContain('10 kg × R$ 89,90')
    expect(box()).toContain('R$ 899,00')
    expect(box()).toContain('Baixa pelo custo médio')
  })
})
