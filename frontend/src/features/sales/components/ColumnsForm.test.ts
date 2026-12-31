import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseSelect } from '@/shared/components'

import { importResult } from '../fixtures'
import type { ColumnMapping } from '../types'
import ColumnsForm from './ColumnsForm.vue'

const columns = importResult().columns

describe('ColumnsForm', () => {
  it('sends the whole mapping when a column changes, and locks while it reads', async () => {
    // Sales 11 · case 13
    const wrapper = mount(ColumnsForm, { props: { columns: { ...columns, headers: [...columns.headers, 'qtd'] } } })
    const selects = wrapper.findAllComponents(BaseSelect)
    expect(wrapper.text()).toContain('Colunas reconhecidas pelo cabeçalho do arquivo. Confira e ajuste se precisar.')
    expect(selects.map((select) => select.props('modelValue'))).toEqual(['codigo', 'nome', 'quantidade', 'valor', 'total'])

    selects[2]!.vm.$emit('update:modelValue', 'qtd')
    selects[3]!.vm.$emit('update:modelValue', null)

    expect(wrapper.emitted('change')).toEqual([
      [{ code_column: 'codigo', name_column: 'nome', quantity_column: 'qtd', price_column: 'valor', total_column: 'total' }],
      [{ code_column: 'codigo', name_column: 'nome', quantity_column: 'quantidade', price_column: '', total_column: 'total', value_confirmed: 'true' }],
    ])
    await wrapper.setProps({ disabled: true })
    expect(wrapper.findAllComponents(BaseSelect).every((select) => select.props('disabled'))).toBe(true)
  })

  it('summarizes the saved columns and opens them on "Ajustar"', async () => {
    // Sales 11 · case 13
    const wrapper = mount(ColumnsForm, { props: { columns: { ...columns, source: 'profile' as const } } })

    expect(wrapper.get('[data-part="saved-columns"]').text()).toContain(
      'Usando as colunas salvas: código = codigo, nome = nome, quantidade = quantidade, valor unitário = valor, total = total.',
    )
    expect(wrapper.findAllComponents(BaseSelect)).toHaveLength(0)
    await wrapper.findAll('button').find((button) => button.text() === 'Ajustar')!.trigger('click')
    expect(wrapper.findAllComponents(BaseSelect)).toHaveLength(5)
  })

  it('confirms the value columns only when the price or the total changes, or they were already confirmed', () => {
    // Sales 32 · case 03
    const emitted = (saved: typeof columns, field: number, value: string | null) => {
      const wrapper = mount(ColumnsForm, { props: { columns: saved } })
      wrapper.findAllComponents(BaseSelect)[field]!.vm.$emit('update:modelValue', value)
      return (wrapper.emitted('change')![0] as [ColumnMapping])[0].value_confirmed
    }

    expect(emitted(columns, 1, 'codigo')).toBeUndefined()
    expect(emitted(columns, 3, 'total')).toBe('true')
    expect(emitted(columns, 4, null)).toBe('true')
    expect(emitted({ ...columns, value_confirmed: true }, 1, 'codigo')).toBe('true')
  })

  it.each([
    [{ price: 'valor', total: 'total' }, 'valor unitário = valor, total = total.'],
    [{ price: 'Valor', total: null }, 'valor unitário = Valor (preço de cada unidade).'],
    [{ price: null, total: 'Valor' }, 'total = Valor.'],
    [{ price: null, total: null }, 'sem coluna de valor.'],
  ])('summarizes the saved value columns %o', (values, summary) => {
    // Sales 32 · case 03
    const wrapper = mount(ColumnsForm, { props: { columns: { ...columns, source: 'profile' as const, ...values } } })

    expect(wrapper.get('[data-part="saved-columns"] p').text()).toBe(
      `Usando as colunas salvas: código = codigo, nome = nome, quantidade = quantidade, ${summary}`,
    )
  })

  it('tells what a missing total means', () => {
    const wrapper = mount(ColumnsForm, { props: { columns } })

    expect(wrapper.get('[data-field="total_column"]').text()).toContain('Sem o total, o faturamento é o valor unitário vezes a quantidade.')
  })

  it('offers "Nenhuma" only on the optional columns and shows a column error', () => {
    const wrapper = mount(ColumnsForm, { props: { columns, errors: { quantity_column: 'Não encontramos a coluna.' } } })
    const options = wrapper.findAllComponents(BaseSelect).map((select) => select.props('options')[0].label)

    expect(options).toEqual(['codigo', 'codigo', 'codigo', 'Nenhuma', 'Nenhuma'])
    expect(wrapper.get('[data-field="quantity_column"]').text()).toContain('Não encontramos a coluna.')
  })
})
