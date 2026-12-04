import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { CHOSEN_MOLHO, lotRef, preview, previewItem } from '../fixtures'
import type { PreviewItem, SelectionLine } from '../types'
import OperatorCard from './OperatorCard.vue'
import OrderPreviewTable from './OrderPreviewTable.vue'
import SelectedRecipeCard from './SelectedRecipeCard.vue'

const LINE: SelectionLine = { recipe: CHOSEN_MOLHO, quantity: '3', recipeError: null, quantityError: null }

describe('SelectedRecipeCard', () => {
  it('shows the recipe without any stock badge', () => {
    // Production 05 · case 06; Production 21 · case 9
    const wrapper = mount(SelectedRecipeCard, { props: { line: LINE } })
    const text = wrapper.text()

    for (const label of ['Insumos validados em estoque', 'Saldo parcial', 'Insumos em falta']) expect(text).not.toContain(label)
    expect(text).toContain('Rendimento da ficha: 3 L')
    expect(text).toContain('Sub-receita • Bases, Molhos & Caldos')
  })

  it('explains an invalid volume and the error of the API on the recipe', () => {
    const wrapper = mount(SelectedRecipeCard, {
      props: { line: { ...LINE, quantity: '0', recipeError: 'Esta ficha técnica está inativa.' } },
    })

    expect(wrapper.text()).toContain('Informe um volume maior que zero.')
    expect(wrapper.get('[data-part="recipe-error"]').text()).toBe('Esta ficha técnica está inativa.')
    expect(wrapper.get('button[aria-label="Remover Molho de Tomate Rústico"]').text()).toBe('Remover')
  })
})

describe('OrderPreviewTable', () => {
  const semi = (key: 'caldo' | 'tomate', fields: Partial<PreviewItem> = {}) =>
    previewItem(key, { ...fields, item: { ...previewItem(key).item, kind: 'semi_prepared' } })

  it('shows up to three lots to use first, "Nenhum lote válido" and a dash for the raw item', () => {
    // Production 21 · case 8
    const lots = ['77', '78', '79', '80'].map((suffix, index) => lotRef(`OP-2026-0${suffix}`, `2026-11-0${index + 5}T12:00:00Z`, suffix))
    const wrapper = mount(OrderPreviewTable, {
      props: { preview: preview([semi('caldo', { use_first: lots }), semi('tomate'), previewItem('alho')]) },
    })
    const [caldo, tomate, alho] = wrapper.findAll('tbody tr')

    const first = caldo!.findAll('[data-part="use-first"] li').map((line) => line.text())
    expect(first).toEqual(['OP-2026-077 vence 05/11', 'OP-2026-078 vence 06/11', 'OP-2026-079 vence 07/11'])
    expect(tomate!.get('[data-part="use-first"]').text()).toBe('Nenhum lote válido')
    expect(alho!.get('[data-part="use-first"]').text()).toBe('—')
    expect(wrapper.findAll('thead th').map((cell) => cell.text())).toEqual(['Insumo', 'Qtd. necessária', 'Usar primeiro'])
  })

  it('says nothing about stock: only the note of the opening', () => {
    // Production 21 · case 9
    const wrapper = mount(OrderPreviewTable, { props: { preview: preview([previewItem('tomate'), previewItem('alho')]) } })

    const text = wrapper.text()
    for (const label of ['Saldo livre', 'Estoque OK', 'Atenção necessária', 'Status estoque']) expect(text).not.toContain(label)
    expect(wrapper.get('[data-part="preview-note"]').text()).toBe(
      'Abrir não reserva nem confere saldo. O semi-preparado sai do estoque quando a etiqueta é lida na OP; o bruto, na contagem.',
    )
  })

  it('marks an inactive and a semi-prepared item', () => {
    // Production 05 · case 09
    const wrapper = mount(OrderPreviewTable, {
      props: {
        preview: preview([previewItem('alho', { item: { ...previewItem('alho').item, is_active: false } }), semi('caldo')]),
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
