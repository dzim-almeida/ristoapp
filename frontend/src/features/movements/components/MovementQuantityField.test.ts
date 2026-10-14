import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h, ref } from 'vue'

import { BaseDecimalInput } from '@/shared/components'

import { BOX, movementItem } from '../fixtures'
import type { MovementKind } from '../schemas/movement-form.schema'
import type { MovementItem, Unit } from '../types'
import MovementQuantityField from './MovementQuantityField.vue'

function mountField(props: {
  item?: MovementItem
  kind?: MovementKind
  unit?: Unit | null
  packageId?: string | null
  quantity?: string | null
  outgoing?: boolean
  label?: string
}) {
  const unit = ref<Unit | null>(props.unit === undefined ? 'kg' : props.unit)
  const packageId = ref<string | null>(props.packageId ?? null)
  const quantity = ref<string | null>(props.quantity ?? null)
  const wrapper = mount({
    setup: () => () =>
      h(MovementQuantityField, {
        item: props.item ?? movementItem(),
        kind: props.kind ?? 'purchase',
        unit: unit.value,
        packageId: packageId.value,
        quantity: quantity.value,
        label: props.label ?? 'Entrada',
        outgoing: props.outgoing ?? false,
        'onUpdate:unit': (value: Unit | null) => (unit.value = value),
        'onUpdate:packageId': (value: string | null) => (packageId.value = value),
        'onUpdate:quantity': (value: string | null) => (quantity.value = value),
      }),
  })
  const select = () => wrapper.getComponent({ name: 'BaseSelect' })
  const optionLabels = () => select().props('options').map((option: { label: string }) => option.label)
  return { wrapper, unit, packageId, quantity, select, optionLabels, preview: () => wrapper.get('[data-part="preview"]').text() }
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
    // Revision of Transactions 09: an outgoing type (no packages) and the mark of the stock unit
    const unitsOf = (item: MovementItem, unit: Unit) =>
      mountField({ item, unit, kind: 'production_use', outgoing: true, label: 'Saída' }).optionLabels()
    expect(unitsOf(movementItem({ base_unit: 'ml', unit: 'l' }), 'l')).toEqual(['Litro (L) • Padrão do estoque', 'Mililitro (ml)'])
    expect(unitsOf(movementItem({ base_unit: 'un', unit: 'un' }), 'un')).toEqual(['Unidade (un) • Padrão do estoque'])

    const { wrapper, quantity } = mountField({ quantity: '1.5' })
    wrapper.getComponent({ name: 'BaseSelect' }).vm.$emit('update:modelValue', 'g')
    await wrapper.vm.$nextTick()

    expect(quantity.value).toBeNull()
    expect(wrapper.getComponent(BaseDecimalInput).props('places')).toBe(0)
  })

  it('offers the units and the active packages on an entry', () => {
    // Transactions 09 · case 06
    const { wrapper, optionLabels } = mountField({})

    expect(wrapper.text()).toContain('Tipo de embalagem / unidade')
    expect(optionLabels()).toEqual(['Quilograma (kg) • Padrão do estoque', 'Grama (g)', 'Caixa 12 kg (12 kg)'])
  })

  it('counts packages and shows their equivalence once one is chosen', async () => {
    // Transactions 09 · case 07
    const { wrapper, unit, packageId, quantity, select, preview } = mountField({ quantity: '15' })

    select().vm.$emit('update:modelValue', `package:${BOX.id}`)
    await wrapper.vm.$nextTick()
    expect([packageId.value, unit.value, quantity.value]).toEqual([BOX.id, null, null])
    expect(wrapper.get('[data-part="equivalence"]').text()).toBe('Equivalência: 1 Caixa 12 kg = 12 kg no estoque')
    expect(wrapper.text()).toContain('Quantidade de embalagens')
    expect(wrapper.getComponent(BaseDecimalInput).props('places')).toBe(0)
    expect(wrapper.getComponent(BaseDecimalInput).props('suffix')).toBeUndefined()

    quantity.value = '2'
    await wrapper.vm.$nextTick()
    expect(preview()).toBe('Entrada: +2 Caixa 12 kg (24 kg) · Novo saldo: 69,5 kg')
  })

  it('keeps outgoing types on units and hints when the item has no active package', () => {
    // Transactions 09 · case 08
    const outgoing = mountField({ kind: 'production_use', outgoing: true, label: 'Saída' })
    expect(outgoing.wrapper.text()).toContain('Unidade')
    expect(outgoing.wrapper.text()).not.toContain('Tipo de embalagem / unidade')
    expect(outgoing.optionLabels()).toEqual(['Quilograma (kg) • Padrão do estoque', 'Grama (g)'])

    const bare = mountField({ item: movementItem({ packages: [] }) })
    expect(bare.wrapper.text()).toContain('Sem embalagens ativas. Cadastre no detalhe do insumo.')
  })
})
