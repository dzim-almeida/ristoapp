import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h, nextTick, ref } from 'vue'

import { BOX, entrySupplier, movementItem } from '../fixtures'
import type { CostMode, Direction, MovementKind } from '../schemas/movement-form.schema'
import type { EntrySupplier, MovementItem, MovementPackage, Unit } from '../types'
import MovementCostSection from './MovementCostSection.vue'

interface Setup {
  kind?: MovementKind
  direction?: Direction
  item?: MovementItem
  unit?: Unit | null
  package?: MovementPackage | null
  quantity?: string | null
  cost?: string | null
  mode?: CostMode
  supplier?: EntrySupplier | null
}

function mountSection(setup: Setup) {
  const cost = ref<string | null>(setup.cost ?? null)
  const mode = ref<CostMode>(setup.mode ?? 'unit_price')
  const wrapper = mount({
    setup: () => () =>
      h(MovementCostSection, {
        kind: setup.kind ?? 'purchase',
        direction: setup.direction ?? 'increase',
        item: setup.item ?? movementItem(),
        unit: setup.unit === undefined ? 'kg' : setup.unit,
        package: setup.package ?? null,
        quantity: setup.quantity ?? '15',
        costMode: mode.value,
        cost: cost.value,
        'onUpdate:cost': (value: string | null) => (cost.value = value),
        'onUpdate:costMode': (value: CostMode) => (mode.value = value),
        supplier: setup.supplier ?? null,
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
    expect(box()).toContain('Preço por kg · R$ 100,00')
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

    expect(box()).toContain('Valor total da saída')
    expect(box()).toContain('10 kg × R$ 89,90')
    expect(box()).toContain('R$ 899,00')
    expect(box()).toContain('Baixa pelo custo médio')
  })

  it('prices an entry by package, with its equivalent and the last purchase per package', () => {
    // Transactions 09 · case 09
    const { wrapper, box } = mountSection({ unit: null, package: BOX, quantity: '2', cost: '1080' })

    const modes = wrapper.getComponent({ name: 'BaseSegmentedControl' }).props('options').map((option: { label: string }) => option.label)
    expect(modes).toEqual(['Preço por Caixa 12 kg', 'Valor total das embalagens'])
    expect(wrapper.text()).toContain('Equivale a R$ 90,00 / kg')
    expect(wrapper.text()).toContain('Última compra: R$ 1.078,80 / Caixa 12 kg')
    expect(box()).toContain('2 Caixa 12 kg × R$ 1.080,00')
    expect(wrapper.get('[data-part="cost-total"]').text()).toBe('R$ 2.160,00')
  })

  it('takes the total of all the packages and shows the price of one', () => {
    // Transactions 09 · case 09b
    const { wrapper, box } = mountSection({ unit: null, package: BOX, quantity: '2', cost: '2160', mode: 'total' })

    expect(wrapper.text()).toContain('Valor total das embalagens')
    expect(box()).toContain('Preço por Caixa 12 kg · R$ 1.080,00')
    expect(wrapper.text()).toContain('Equivale a R$ 90,00 / kg')
  })

  it('compares the price of a package with the last purchase of a package', () => {
    // Transactions 09 · case 10
    const { wrapper } = mountSection({ unit: null, package: BOX, quantity: '2', cost: '2000' })

    expect(wrapper.get('[data-part="price-warning"]').text()).toBe(
      'Preço 85% acima da última compra (R$ 1.078,80 / Caixa 12 kg). Confira antes de confirmar.',
    )
  })

  it('shows the value boxes of the Figma, with the R$ tile and the caption', () => {
    // Transactions 10 · case 09
    const entry = mountSection({ cost: '89.90' })
    const entryBox = entry.box().replace(/\s+/g, ' ')
    expect(entryBox).toContain('Valor total da entrada')
    expect(entryBox).toContain('15 kg × R$ 89,90')
    expect(entryBox).toContain('R$ 1.348,50')
    expect(entryBox).toContain('Custo atualizado')
    expect(entry.wrapper.get('[data-part="cost-tile"]').classes()).toContain('bg-success-soft')

    const outgoing = mountSection({ kind: 'production_use', quantity: '10' })
    const outgoingBox = outgoing.box().replace(/\s+/g, ' ')
    expect(outgoingBox).toContain('Valor total da saída')
    expect(outgoingBox).toContain('R$ 899,00')
    expect(outgoingBox).toContain('Baixa pelo custo médio')
    expect(outgoing.wrapper.get('[data-part="cost-tile"]').classes()).toContain('bg-danger-soft')
  })
})

describe('MovementCostSection · price of the supplier (Transactions 23)', () => {
  const notice = (setup: Setup) => mountSection(setup).wrapper.find('[data-part="supplier-price-notice"]')

  it('39: a cost above the price of the supplier says the price goes up', () => {
    const found = notice({ cost: '5.80', supplier: entrySupplier() })
    expect(found.text()).toBe('O preço de Hortifrúti São José passa de R$ 5,20 / kg para R$ 5,80 / kg.')
    expect(found.attributes('role')).toBe('status')
  })

  it('40: a supplier without a price gets the cost as its price', () => {
    expect(notice({ cost: '5.80', supplier: entrySupplier({ price: null }) }).text()).toBe(
      'Esta entrada define o preço de Hortifrúti São José: R$ 5,80 / kg.',
    )
  })

  it('41: nothing for an equal or an empty cost', () => {
    expect(notice({ cost: '5.20', supplier: entrySupplier() }).exists()).toBe(false)
    expect(notice({ cost: null, supplier: entrySupplier() }).exists()).toBe(false)
  })

  it('42: by package the cost is brought to the display unit', () => {
    // Caixa 12 kg at R$ 72,00 = R$ 6,00 / kg
    expect(notice({ package: BOX, unit: null, quantity: '2', cost: '72.00', supplier: entrySupplier() }).text()).toContain('para R$ 6,00 / kg')
  })

  it('43: in the "Valor total" mode the price is the total over the quantity', () => {
    // R$ 60,00 for 10 kg = R$ 6,00 / kg
    expect(notice({ mode: 'total', quantity: '10', cost: '60.00', supplier: entrySupplier() }).text()).toContain('para R$ 6,00 / kg')
  })

  it('44: no notice without a supplier, nor outside the Entrada', () => {
    expect(notice({ cost: '5.80' }).exists()).toBe(false)
    expect(notice({ kind: 'stock_adjustment', direction: 'increase', cost: '5.80', supplier: entrySupplier() }).exists()).toBe(false)
  })
})
