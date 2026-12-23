import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseDecimalInput, BaseSelect } from '@/shared/components'

import type { UnitChangeValues } from '../schemas/unit-change.schema'
import type { Item } from '../types'
import { CHEESE, unitChangePreview } from './unit-change.fixtures'
import UnitChangeForm from './UnitChangeForm.vue'

function mountForm(props: Record<string, unknown> = {}, item: Item = CHEESE, values: Partial<UnitChangeValues> = {}) {
  return mount(UnitChangeForm, {
    props: { item, hasStock: true, modelValue: { unit: 'un', quantity: '50.000', equivalentUnit: 'g', ...values }, ...props },
  })
}

describe('UnitChangeForm', () => {
  it('asks what the stock is worth, or what one new unit is worth', () => {
    // case 2
    expect(mountForm().text()).toContain('10 kg de Queijo equivalem a quantas unidades?')
    expect(mountForm({}, CHEESE, { unit: 'l' }).text()).toContain('equivalem a quantos litros?')
    expect(mountForm({}, { ...CHEESE, stock: '1.500' }).text()).toContain('1,5 kg de Queijo equivale a quantas unidades?')

    const empty = mountForm({ hasStock: false }, { ...CHEESE, stock: '0.000' })
    expect(empty.text()).toContain('1 un de Queijo equivale a quanto?')
    const [, equivalent] = empty.findAllComponents(BaseSelect)
    expect(equivalent!.props('options').map((option) => option.value)).toEqual(['kg', 'g'])
    expect(empty.findComponent(BaseDecimalInput).props('places')).toBe(0)
  })

  it('offers only the units of another quantity, and asks again when it changes', () => {
    // case 3
    const wrapper = mountForm()
    const select = wrapper.findComponent(BaseSelect)
    expect(select.props('options').map((option) => option.value)).toEqual(['l', 'ml', 'un'])
    select.vm.$emit('update:modelValue', 'l')
    expect(wrapper.emitted('update:modelValue')!.at(-1)).toEqual([{ unit: 'l', quantity: null, equivalentUnit: 'g' }])
    expect(mountForm({}, CHEESE, { unit: null }).find('input[name="quantity"]').exists()).toBe(false)
  })

  it('shows what the API answered, exact or rounded', () => {
    // case 4
    const exact = mountForm({ preview: unitChangePreview() })
    expect(exact.get('[data-part="effect"]').text()).toBe('1 un = 200 g · R$ 10,00 por un · Valor do estoque: R$ 500,00 (não muda)')
    expect(exact.get('[data-part="sanity"]').text()).toContain('Confira: 1 un tem mesmo 200 g?')

    const conversion = { new_unit: 'un' as const, equivalent_quantity: '333', equivalent_unit: 'g' as const, is_exact: false }
    const rounded = mountForm({ preview: unitChangePreview({ conversion }) })
    expect(rounded.get('[data-part="effect"]').text()).toContain('1 un = cerca de 333 g')
    expect(rounded.get('[data-part="sanity"]').text()).toContain('1 un tem mesmo cerca de 333 g?')
  })

  it('lists what blocks the change, one message per line', () => {
    // case 5
    const blocks = [
      { code: 'ITEM_IN_OPEN_COUNT', message: 'Contagem aberta.' },
      { code: 'ITEM_LINKED_TO_REGISTER', message: 'Vínculo com a venda.' },
    ]
    const wrapper = mountForm({ preview: unitChangePreview({ review_token: null, blocks }) })
    expect(wrapper.findAll('[data-part="blocks"] li').map((line) => line.text())).toEqual(['Contagem aberta.', 'Vínculo com a venda.'])
  })

  it('puts a message under its field, or offers to try again', async () => {
    const field = mountForm({ problem: { message: 'O saldo mudou.', field: 'quantity' } })
    expect(field.get('[data-field="quantity"]').text()).toContain('O saldo mudou.')
    const general = mountForm({ problem: { message: 'Sem conexão.' } })
    await general.get('[data-part="problem"] button').trigger('click')
    expect(general.emitted('retry')).toHaveLength(1)
  })
})
