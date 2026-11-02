import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { CHOSEN_MOLHO, preview, previewItem } from '../fixtures'
import type { SelectionLine, StockStatus } from '../types'
import OperatorCard from './OperatorCard.vue'
import OrderPreviewTable from './OrderPreviewTable.vue'
import SelectedRecipeCard from './SelectedRecipeCard.vue'

const LINE: SelectionLine = { recipe: CHOSEN_MOLHO, quantity: '3', recipeError: null, quantityError: null }

describe('SelectedRecipeCard', () => {
  it('shows the badge of each preview status, and none before the preview', () => {
    // Production 05 · case 06
    const badge = (status: StockStatus | null) => {
      const wrapper = mount(SelectedRecipeCard, { props: { line: LINE, status } })
      const text = wrapper.text()
      wrapper.unmount()
      return text
    }

    expect(badge('available')).toContain('Insumos validados em estoque')
    expect(badge('partial')).toContain('Saldo parcial')
    expect(badge('missing')).toContain('Insumos em falta')
    const none = badge(null)
    for (const label of ['Insumos validados em estoque', 'Saldo parcial', 'Insumos em falta']) expect(none).not.toContain(label)
    expect(none).toContain('Rendimento da ficha: 3 L')
    expect(none).toContain('Sub-receita • Bases, Molhos & Caldos')
  })

  it('explains an invalid volume and the error of the API on the recipe', () => {
    const wrapper = mount(SelectedRecipeCard, {
      props: { line: { ...LINE, quantity: '0', recipeError: 'Esta ficha técnica está inativa.' }, status: null },
    })

    expect(wrapper.text()).toContain('Informe um volume maior que zero.')
    expect(wrapper.get('[data-part="recipe-error"]').text()).toBe('Esta ficha técnica está inativa.')
    expect(wrapper.get('button[aria-label="Remover Molho de Tomate Rústico"]').text()).toBe('Remover')
  })
})

describe('OrderPreviewTable', () => {
  it('marks the partial item and asks for attention', () => {
    // Production 05 · case 07
    const wrapper = mount(OrderPreviewTable, {
      props: {
        preview: preview([
          previewItem('tomate', { status: 'partial', required_quantity: '60.000', free_quantity: '50.000' }),
          previewItem('alho', { required_quantity: '1.000', free_quantity: '2.000' }),
        ]),
      },
    })
    const [tomate, alho] = wrapper.findAll('tbody tr')

    expect(tomate!.get('[data-part="free"]').classes()).toContain('text-danger-text')
    expect(tomate!.text()).toContain('Parcial')
    expect(alho!.get('[data-part="free"]').classes()).not.toContain('text-danger-text')
    const footer = wrapper.get('[data-part="preview-footer"]').text()
    expect(footer).toContain('Há 1 insumo com saldo livre insuficiente ou parcial para esta produção.')
    expect(footer).toContain('Atenção necessária')
  })

  it('says the stock is fine when every item is available', () => {
    // Production 05 · case 08
    const wrapper = mount(OrderPreviewTable, { props: { preview: preview([previewItem('tomate'), previewItem('alho')]) } })

    const footer = wrapper.get('[data-part="preview-footer"]').text()
    expect(footer).toContain('Todos os insumos têm saldo livre suficiente para esta produção.')
    expect(footer).toContain('Estoque OK')
  })

  it('marks an inactive and a semi-prepared item', () => {
    // Production 05 · case 09
    const wrapper = mount(OrderPreviewTable, {
      props: {
        preview: preview([
          previewItem('alho', { item: { ...previewItem('alho').item, is_active: false } }),
          previewItem('caldo', { item: { ...previewItem('caldo').item, kind: 'semi_prepared' } }),
        ]),
      },
    })
    const [alho, caldo] = wrapper.findAll('tbody tr')

    expect(alho!.text()).toContain('Inativo')
    expect(caldo!.text()).toContain('Semi-preparado')
  })
})

describe('OperatorCard', () => {
  it('shows the name and the role of the signed-in user', () => {
    // Production 05 · case 16
    const wrapper = mount(OperatorCard, { props: { name: 'Ana Souza', role: 'cook' } })

    expect(wrapper.text()).toContain('Ana Souza')
    expect(wrapper.text()).toContain('Cozinheiro')
  })
})
