import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseSelect } from '@/shared/components'

import { importResult } from '../fixtures'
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
      [{ code_column: 'codigo', name_column: 'nome', quantity_column: 'quantidade', price_column: '', total_column: 'total' }],
    ])
    await wrapper.setProps({ disabled: true })
    expect(wrapper.findAllComponents(BaseSelect).every((select) => select.props('disabled'))).toBe(true)
  })

  it('summarizes the saved columns and opens them on "Ajustar"', async () => {
    // Sales 11 · case 13
    const wrapper = mount(ColumnsForm, { props: { columns: { ...columns, source: 'profile' as const } } })

    expect(wrapper.get('[data-part="saved-columns"]').text()).toContain(
      'Usando as colunas salvas: código = codigo, nome = nome, quantidade = quantidade.',
    )
    expect(wrapper.findAllComponents(BaseSelect)).toHaveLength(0)
    await wrapper.findAll('button').find((button) => button.text() === 'Ajustar')!.trigger('click')
    expect(wrapper.findAllComponents(BaseSelect)).toHaveLength(5)
  })

  it('offers "Nenhuma" only on the optional columns and shows a column error', () => {
    const wrapper = mount(ColumnsForm, { props: { columns, errors: { quantity_column: 'Não encontramos a coluna.' } } })
    const options = wrapper.findAllComponents(BaseSelect).map((select) => select.props('options')[0].label)

    expect(options).toEqual(['codigo', 'codigo', 'codigo', 'Nenhuma', 'Nenhuma'])
    expect(wrapper.get('[data-field="quantity_column"]').text()).toContain('Não encontramos a coluna.')
  })
})
