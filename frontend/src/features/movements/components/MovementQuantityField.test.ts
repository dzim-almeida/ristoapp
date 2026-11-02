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
  // The preview box reads as one sentence: "Entrada calculada: +15 kg. Novo saldo: 60,5 kg" (Transactions 10)
  const preview = () => wrapper.get('[data-part="preview"]').text().replace(/\s+/g, ' ').trim()
  return { wrapper, unit, packageId, quantity, select, optionLabels, preview }
}

describe('MovementQuantityField', () => {
  it('previews an entry and the new balance', () => {
    // Transactions 06 · case 07
    const { preview } = mountField({ quantity: '15' })

    expect(preview()).toBe('Entrada calculada: +15 kg. Novo saldo: 60,5 kg')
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
    expect(preview()).toBe('Saída calculada: -45,5 kg. Novo saldo: 0 kg')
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
    expect(preview()).toBe('Entrada calculada: +2 Caixa 12 kg (24 kg). Novo saldo: 69,5 kg')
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

  it('shows the preview in a box of the Figma, green for entries and red for outgoing ones', async () => {
    // Transactions 10 · case 06
    const entry = mountField({ quantity: '15' })
    expect(entry.preview()).toBe('Entrada calculada: +15 kg. Novo saldo: 60,5 kg')
    expect(entry.wrapper.get('[data-part="preview-box"]').classes()).toContain('bg-success-soft/70')

    const outgoing = mountField({ kind: 'production_use', quantity: '10', outgoing: true, label: 'Saída' })
    expect(outgoing.preview()).toBe('Saída calculada: -10 kg. Novo saldo: 35,5 kg')
    expect(outgoing.wrapper.get('[data-part="preview-box"]').classes()).toContain('bg-danger-soft')

    const short = mountField({ kind: 'production_use', quantity: '50', outgoing: true, label: 'Saída' })
    expect(short.preview()).toBe('Saldo insuficiente: disponível 45,5 kg')
  })

  it('adds the shortcuts in the chosen unit or package and clears with "Zerar"', async () => {
    // Transactions 10 · case 07
    const button = (wrapper: ReturnType<typeof mountField>['wrapper'], label: string) =>
      wrapper.findAll('[data-part="shortcuts"] button').find((node) => node.text() === label)!

    const kilos = mountField({ quantity: '2' })
    await button(kilos.wrapper, '+5').trigger('click')
    expect(kilos.quantity.value).toBe('7.000')
    expect(button(kilos.wrapper, '+5').attributes('aria-label')).toBe('Somar 5 kg')

    const boxes = mountField({ unit: null, packageId: BOX.id, quantity: '2' })
    await button(boxes.wrapper, '+1').trigger('click')
    expect(boxes.quantity.value).toBe('3')
    expect(button(boxes.wrapper, '+1').attributes('aria-label')).toBe('Somar 1 Caixa 12 kg')

    await button(boxes.wrapper, 'Zerar').trigger('click')
    expect(boxes.quantity.value).toBeNull()

    const outgoing = mountField({ kind: 'production_use', outgoing: true, label: 'Saída' })
    expect(outgoing.wrapper.findAll('[data-part="shortcuts"] button').map((node) => node.text())).toEqual([
      '-1',
      '-5',
      '-10',
      'Tudo',
      'Zerar',
    ])
  })

  it('shows the selected unit or package beside the quantity label', () => {
    // Transactions 10 · case 08
    expect(mountField({}).wrapper.get('[data-part="selected-unit"]').text()).toBe('kg')
    expect(mountField({ unit: null, packageId: BOX.id }).wrapper.get('[data-part="selected-unit"]').text()).toBe(
      'Caixa 12 kg',
    )
  })

  it('"Tudo" takes the free stock in a Saída and the whole balance in a Perda', async () => {
    // Transactions 12 · case 09: 50 kg, 45 kg reserved
    const item = movementItem({ stock: '50.000', reserved_quantity: '45.000', free_quantity: '5.000' })
    for (const [kind, expected] of [['production_use', '5.000'], ['waste', '50.000']] as const) {
      const { wrapper, quantity } = mountField({ item, kind, outgoing: true, label: 'Saída' })
      await wrapper.findAll('button').find((button) => button.text() === 'Tudo')!.trigger('click')
      expect(quantity.value).toBe(expected)
      wrapper.unmount()
    }
  })

  it('warns when a Perda takes the balance under the reserved stock', () => {
    // Transactions 12 · case 10: 50 kg − 10 kg = 40 kg, 45 kg reserved
    const item = movementItem({ stock: '50.000', reserved_quantity: '45.000', free_quantity: '5.000' })
    const loss = mountField({ item, kind: 'waste', outgoing: true, label: 'Perda', quantity: '10' })
    const small = mountField({ item, kind: 'waste', outgoing: true, label: 'Perda', quantity: '5' })

    expect(loss.wrapper.get('[data-part="below-reserved"]').text()).toBe(
      'O saldo ficará abaixo do reservado para produção (45 kg). As ordens pendentes podem não conseguir concluir.',
    )
    expect(small.wrapper.find('[data-part="below-reserved"]').exists()).toBe(false)
  })
})

