// Fixtures of the change of unit (Inventory 64): tests and stories only
import type { UnitChangePreview, UnitChangeRecipe } from '../schemas/unit-change.schema'
import type { Item } from '../types'

export const CHEESE: Item = {
  id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
  name: 'Queijo',
  sku: 'PRD-00124',
  description: null,
  category: null,
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'kg',
  base_unit: 'g',
  min_stock: '5.000',
  max_stock: '30.000',
  stock: '10.000',
  stock_level: 'ideal',
  average_cost: '50.0000',
  last_purchase_cost: '50.0000',
  stock_value: '500.00',
  is_active: true,
  is_newly_created: false,
  last_counted_at: null,
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  packages: [],
  replaced_by: null,
  replaces: null,
  previous_packages: [],
  created_at: '2026-10-08T17:00:37Z',
  updated_at: '2026-10-08T17:00:37Z',
}

export const NEW_CHEESE: Item = {
  ...CHEESE,
  id: '77777777-7777-4777-8777-777777777777',
  unit: 'un',
  base_unit: 'un',
  min_stock: '25.000',
  max_stock: '150.000',
  stock: '50.000',
  average_cost: '10.0000',
  last_purchase_cost: '10.0000',
  replaces: { id: CHEESE.id, name: 'Queijo (kg)', unit: 'kg' },
}

export function unitChangeRecipe(overrides: Partial<UnitChangeRecipe> = {}): UnitChangeRecipe {
  return {
    recipe_id: '11111111-1111-4111-8111-111111111111',
    code: 'FT-0001',
    name: 'Pizza',
    is_active: true,
    old_quantity: '0.200',
    old_unit: 'kg',
    new_quantity: '1.000',
    new_unit: 'un',
    old_line_cost: '10.00',
    new_line_cost: '10.00',
    deviation_percent: '0.00',
    is_zero: false,
    ...overrides,
  }
}

/** 10 kg became 50 un. */
export function unitChangePreview(overrides: Partial<UnitChangePreview> = {}): UnitChangePreview {
  return {
    review_token: 'a'.repeat(64),
    item: { id: CHEESE.id, name: 'Queijo', unit: 'kg', stock: '10.000', average_cost: '50.0000', stock_value: '500.00' },
    new_item: { name: 'Queijo', unit: 'un', stock: '50.000', average_cost: '10.0000', stock_value: '500.00', min_stock: '25.000', max_stock: '150.000' },
    conversion: { new_unit: 'un', equivalent_quantity: '200', equivalent_unit: 'g', is_exact: true },
    old_item_name: 'Queijo (kg)',
    lost_packages: [],
    suppliers: [],
    recipes: [unitChangeRecipe()],
    moved: { purchases: 0, purchase_lists: 0, count_groups: 0, open_counts: 0, production_orders: 0 },
    blocks: [],
    ...overrides,
  }
}

/** Everything the screen can show at once. */
export const FULL_PREVIEW = unitChangePreview({
  lost_packages: ['Caixa', 'Peça'],
  suppliers: [{ name: 'Laticínios Alvorada', old_price: '50.0000', new_price: '10.0000' }],
  recipes: [
    unitChangeRecipe(),
    unitChangeRecipe({
      recipe_id: '22222222-2222-4222-8222-222222222222', code: 'FT-0002', name: 'Molho', is_active: false, old_quantity: '0.120',
      new_quantity: '0.600', old_line_cost: '3.60', new_line_cost: '6.00', deviation_percent: '66.67',
    }),
    unitChangeRecipe({
      recipe_id: '33333333-3333-4333-8333-333333333333', code: 'FT-0003', name: 'Farofa', old_quantity: '0.000',
      new_quantity: '0.000', old_line_cost: '0.01', new_line_cost: '0.00', deviation_percent: '-100.00', is_zero: true,
    }),
  ],
  moved: { purchases: 2, purchase_lists: 1, count_groups: 1, open_counts: 1, production_orders: 3 },
})
