import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h, ref } from 'vue'

import { BaseDecimalInput } from '@/shared/components'

import { movementItem } from '../fixtures'
import type { MovementItem, Unit } from '../types'
import MovementQuantityField from './MovementQuantityField.vue'

function mountField(props: { item?: MovementItem; unit?: Unit; quantity?: string | null; outgoing?: boolean; label?: string }) {
  const unit = ref<Unit | null>(props.unit ?? 'kg')
  const quantity = ref<string | null>(props.quantity ?? null)
  const wrapper = mount({
    setup: () => () =>
      h(MovementQuantityField, {
        item: props.item ?? movementItem(),
        unit: unit.value,
        quantity: quantity.value,
        label: props.label ?? 'Entrada',
        outgoing: props.outgoing ?? false,
        'onUpdate:unit': (value: Unit) => (unit.value = value),
        'onUpdate:quantity': (value: string | null) => (quantity.value = value),
      }),
  })
  return { wrapper, unit, quantity, preview: () => wrapper.get('[data-part="preview"]').text() }
}

describe('MovementQuantityField', () => {
  it('previews an entry and the new balance', () => {
    // Transactions 06 · case 07
    const { preview } = mountField({ quantity: '15' })

    expect(preview()).toBe('Entrada: +15 kg · Novo saldo: 60,5 kg')
  })

  it('warns about a balance too small', () => {
    // Transactions 06 · case 08
    const { preview } = mountField({ quantity: '50', outgoing: true, label: 'Saída' })

    expect(preview()).toBe('Saldo insuficiente: disponível 45,5 kg')
  })

  it('"Tudo" goes back to the display unit and takes the whole balance', async () => {
    // Transactions 06 · case 09
    const { wrapper, unit, quantity, preview } = mountField({ unit: 'g', quantity: '500', outgoing: true, label: 'Saída' })

    await wrapper.findAll('button').find((button) => button.text() === 'Tudo')!.trigger('click')

    expect(unit.value).toBe('kg')
    expect(quantity.value).toBe('45.500')
    expect((wrapper.get('input[name="quantity"]').element as HTMLInputElement).value).toBe('45,5')
    expect(preview()).toBe('Saída: -45,5 kg · Novo saldo: 0 kg')
  })

  it('offers the units of the item quantity and whole numbers in g', async () => {
    // Transactions 06 · case 10
    const unitsOf = (item: MovementItem, unit: Unit) => {
      const { wrapper } = mountField({ item, unit })
      return wrapper.getComponent({ name: 'BaseSelect' }).props('options').map((option: { label: string }) => option.label)
    }
    expect(unitsOf(movementItem({ base_unit: 'ml', unit: 'l' }), 'l')).toEqual(['Litro (L)', 'Mililitro (ml)'])
    expect(unitsOf(movementItem({ base_unit: 'un', unit: 'un' }), 'un')).toEqual(['Unidade (un)'])

    const { wrapper, quantity } = mountField({ quantity: '1.5' })
    wrapper.getComponent({ name: 'BaseSelect' }).vm.$emit('update:modelValue', 'g')
    await wrapper.vm.$nextTick()

    expect(quantity.value).toBeNull()
    expect(wrapper.getComponent(BaseDecimalInput).props('places')).toBe(0)
  })
})
