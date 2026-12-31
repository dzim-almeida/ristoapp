import { describe, expect, it } from 'vitest'

import { describeRecipeHistory } from './history'
import type { RecipeHistoryEntry } from './types'

const entry = (action: string, changes: RecipeHistoryEntry['changes'] = null): RecipeHistoryEntry => ({
  id: '11111111-1111-4111-8111-111111111111',
  actor_name: 'Rafael Souza',
  action,
  changes,
  created_at: '2026-12-30T12:00:00Z',
})
const line = (name: string, gross: string, net = gross, unit = 'g') => ({ item_id: 'x', name, unit, gross, net })
const details = (changes: RecipeHistoryEntry['changes']) => describeRecipeHistory(entry('update', changes), 'kg').details

// Tech-spec 38 · case 12
describe('describeRecipeHistory', () => {
  it.each([
    ['create', 'Ficha cadastrada'],
    ['update', 'Ficha alterada'],
    ['deactivate', 'Ficha inativada'],
    ['reactivate', 'Ficha reativada'],
    ['unit_change', 'Unidade de um insumo trocada'],
    ['something_new', 'Ficha alterada'],
  ])('titles the action %s', (action, title) => {
    expect(describeRecipeHistory(entry(action), 'kg')).toEqual({ title, details: [] })
  })

  it('says a dish of several portions was divided only when its quantities were', () => {
    const portions = { from: 4, to: 1 }
    const items = { added: [], removed: [], changed: [{ name: 'Queijo', from: line('Queijo', '800.000'), to: line('Queijo', '200.000') }] }

    expect(describeRecipeHistory(entry('single_dish', { portions, items }), 'un').title).toBe('Dividida para 1 prato')
    // "Já são de 1 prato": the quantities stay
    expect(describeRecipeHistory(entry('single_dish', { portions }), 'un').title).toBe('Corrigida para 1 prato')
  })

  it.each([
    ['name', 'Molho', 'Molho Rústico', 'Nome: Molho → Molho Rústico'],
    ['category', 'Massas', 'Risotos', 'Categoria: Massas → Risotos'],
    ['serving_container', null, 'Bowl', 'Recipiente de serviço: — → Bowl'],
    ['portions', 4, 6, 'Porções: 4 → 6'],
    ['prep_time_minutes', 35, 70, 'Tempo de preparo: 35 min → 1 h 10 min'],
    ['labor_cost', '3.50', '4.00', 'Mão de obra: R$ 3,50 → R$ 4,00'],
    ['additional_costs', '0.00', '1.80', 'Gastos adicionais: R$ 0,00 → R$ 1,80'],
    ['other_fees', '1.20', '0.00', 'Outros valores: R$ 1,20 → R$ 0,00'],
    ['losses_cost', '0.00', '2.00', 'Perdas: R$ 0,00 → R$ 2,00'],
    ['markup', '2.80', '3.00', 'Markup: 2,8 → 3'],
    ['menu_price', '42.00', '46.00', 'Preço de venda: R$ 42,00 → R$ 46,00'],
    ['yield_quantity', '2.500', '3.000', 'Rendimento: 2,5 kg → 3 kg'],
  ])('writes the change of %s', (field, from, to, expected) => {
    expect(details({ [field]: { from, to } }).map((text) => text.replaceAll('\u00a0', ' '))).toEqual([expected])
  })

  it('says only that a long text changed', () => {
    expect(details({ description: { from: 'a', to: 'b' }, steps: { from: 3, to: 3 } })).toEqual([
      'Descrição alterada',
      'Modo de preparo alterado',
    ])
  })

  it('writes the yield with its unit when both changed, in one line', () => {
    expect(details({ yield_quantity: { from: '0.350', to: '1.000' }, yield_unit: { from: 'kg', to: 'un' } })).toEqual([
      'Rendimento: 0,35 kg → 1 un',
    ])
  })

  it('writes the shelf lives in hours, by mode', () => {
    expect(details({ shelf_lives: { from: [{ name: 'Refrigerado', hours: 72 }], to: [{ name: 'Refrigerado', hours: 48 }] } })).toEqual([
      'Validade: Refrigerado 72 h → Refrigerado 48 h',
    ])
    expect(details({ shelf_lives: { from: [], to: [{ name: 'Refrigerado', hours: 72 }, { name: 'Quente', hours: 4 }] } })).toEqual([
      'Validade: — → Refrigerado 72 h, Quente 4 h',
    ])
  })

  it('writes what entered, left and changed in the composition, with the net only when it changed', () => {
    expect(
      details({
        items: {
          added: [line('Parmesão', '25.000')],
          removed: [line('Salsa', '5.000')],
          changed: [
            { name: 'Mussarela', from: line('Mussarela', '100.000', '90.000'), to: line('Mussarela', '120.000', '90.000') },
            { name: 'Tomate', from: line('Tomate', '100.000', '90.000'), to: line('Tomate', '120.000', '100.000') },
            { name: 'Alho', from: line('Alho', '10.000', '9.000'), to: line('Alho', '10.000', '8.000') },
          ],
        },
      }),
    ).toEqual([
      'Incluiu Parmesão (25 g)',
      'Tirou Salsa (5 g)',
      'Mussarela: 100 g → 120 g',
      'Tomate: 100 g → 120 g (líquida: 90 g → 100 g)',
      'Alho, líquida: 9 g → 8 g',
    ])
  })

  it('keeps the two names of an item exchanged for another one', () => {
    const changes = { items: { added: [], removed: [], changed: [{ name: 'Ovo novo', from: line('Ovo', '1.000', '1.000', 'un'), to: line('Ovo novo', '0.050', '0.050', 'kg') }] } }
    expect(describeRecipeHistory(entry('unit_change', changes), 'kg').details).toEqual(['Ovo → Ovo novo: 1 un → 0,05 kg (líquida: 1 un → 0,05 kg)'])
  })

  it('ignores a field it does not know and a value in another shape', () => {
    expect(details({ color: { from: 'a', to: 'b' }, items: 'x', shelf_lives: null, menu_price: 12, name: { from: 'A', to: 'B' } })).toEqual(['Nome: A → B'])
  })
})
