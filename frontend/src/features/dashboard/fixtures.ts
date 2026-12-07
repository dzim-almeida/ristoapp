// Test data of the dashboard: a context with 8 closed cycles, with 3 cycles (S1) and with none (S2).
// The names and ids are invented.
import type { Context, CycleRef } from './types'

function cycle(index: number): CycleRef {
  const ids = [
    '5b1f0c3e-7a6d-4c2e-9f10-000000000001',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000002',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000003',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000004',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000005',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000006',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000007',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000008',
  ]
  // Newest first: the last closed cycle ends on 2026-11-29
  const endDay = `2026-11-${String(29 - index * 7).padStart(2, '0')}`
  const startDay = `2026-11-${String(22 - index * 7).padStart(2, '0')}`
  return {
    execution_id: ids[index],
    code: `CT-00${82 - index}`,
    start_day: startDay,
    end_day: endDay,
    start_cut_at: `${startDay}T07:00:00Z`,
    end_cut_at: `${endDay}T07:00:00Z`,
    from_at: `${startDay}T07:00:00.000001Z`,
    to_at: `${endDay}T07:00:00.000001Z`,
    revised_at: null,
  }
}

export const CONTEXT_8_CYCLES: Context = {
  generated_at: '2026-12-07T12:40:00Z',
  cycles: Array.from({ length: 8 }, (_, index) => cycle(index)),
  latest_closing: {
    execution_id: '5b1f0c3e-7a6d-4c2e-9f10-000000000001',
    code: 'CT-0082',
    cut_at: '2026-11-29T07:00:00Z',
    day: '2026-11-29',
    complete: true,
    missing_items: 0,
    reversed: false,
  },
}

export const CONTEXT_3_CYCLES: Context = { ...CONTEXT_8_CYCLES, cycles: CONTEXT_8_CYCLES.cycles.slice(0, 3) }

export const CONTEXT_NO_CYCLE: Context = { ...CONTEXT_8_CYCLES, cycles: [], latest_closing: null }

// Financial answers (Dashboard 02 §5). The values are consistent: opening + purchases − closing = value.
import type { Financial } from './schemas/financial.schema'

const LAST = CONTEXT_8_CYCLES.cycles[0]
const PREVIOUS = CONTEXT_8_CYCLES.cycles[1]

export const FINANCIAL_READY: Financial = {
  generated_at: '2026-12-07T12:40:00Z',
  state: 'ready',
  top: {
    cycle: LAST,
    cmv: { variation: { previous: '12800.00', change_percent: '4.7', difference: null, direction: 'up' }, no_comparison: null, value: '13400.00' },
    stock_end: { variation: { previous: '50000.00', change_percent: '12.2', difference: null, direction: 'up' }, no_comparison: null, value: '56100.00' },
    purchases: { variation: { previous: '19000.00', change_percent: '10.5', difference: null, direction: 'up' }, no_comparison: null, value: '21000.00' },
    losses: { variation: { previous: '600.00', change_percent: '6.7', difference: null, direction: 'up' }, no_comparison: null, value: '640.00', without_value_count: 0 },
  },
  cmv: {
    cycle: LAST,
    is_last_cycle: true,
    variation: { previous: '12800.00', change_percent: '4.7', difference: null, direction: 'up' },
    no_comparison: null,
    value: '13400.00',
    previous_value: '12800.00',
    calculation: { opening_value: '48500.00', purchases_value: '21000.00', initial_balances_value: '0.00', closing_value: '56100.00' },
    revision: null,
  },
  losses: {
    cycle: LAST,
    is_last_cycle: true,
    total_value: '640.00',
    without_value_count: 0,
    by_category: [
      { category: 'expired', value: '300.00', lines: 2, without_value_count: 0 },
      { category: 'spoiled', value: '200.00', lines: 1, without_value_count: 0 },
      { category: 'count_discard', value: '140.00', lines: 1, without_value_count: 0 },
    ],
  },
  incomplete_closing: null,
}

export const FINANCIAL_NO_CYCLE: Financial = {
  generated_at: '2026-12-07T12:40:00Z',
  state: 'no_cycle',
  top: null,
  cmv: null,
  losses: null,
  incomplete_closing: null,
}

/** The newest closing is incomplete: 12 items missing (frame S3). */
export const FINANCIAL_INCOMPLETE: Financial = {
  ...FINANCIAL_READY,
  incomplete_closing: { execution_id: PREVIOUS.execution_id, missing_items: 12 },
}

// Evolution by closed cycle (Dashboard 13 §5): oldest first. Eight cycles, one cycle (S1) and none (S2).
import type { CountHistory, HistoryCycle } from './schemas/history.schema'

function historyCycle(index: number, value: string, revised = false): HistoryCycle {
  const cycleRef = CONTEXT_8_CYCLES.cycles[7 - index]
  return {
    cycle: cycleRef,
    value,
    is_last_cycle: index === 7,
    variation: index === 0 ? null : { previous: '12800.00', change_percent: '3.3', difference: null, direction: 'up' },
    no_comparison: index === 0 ? 'first_cycle' : null,
    revision: revised ? { at: '2026-11-10T15:00:00Z', reason: 'erro de pesagem', count: 1 } : null,
  }
}

export const HISTORY_8: CountHistory = {
  generated_at: '2026-12-07T12:40:00Z',
  cycles: [
    historyCycle(0, '9800.00'),
    historyCycle(1, '10100.00'),
    historyCycle(2, '11000.00', true),
    historyCycle(3, '10500.00'),
    historyCycle(4, '12000.00'),
    historyCycle(5, '11800.00'),
    historyCycle(6, '12800.00'),
    historyCycle(7, '13400.00'),
  ],
}

export const HISTORY_1: CountHistory = {
  generated_at: HISTORY_8.generated_at,
  cycles: [{ ...historyCycle(7, '13400.00'), variation: null, no_comparison: 'first_cycle' }],
}

export const HISTORY_EMPTY: CountHistory = { generated_at: HISTORY_8.generated_at, cycles: [] }

// Stock today (Dashboard 03 §5): with a complete count, and without any stock.
import type { Stock } from './schemas/stock.schema'

const CATEGORY_ID = (n: number) => `9a0b1c2d-3e4f-4a5b-8c6d-00000000000${n}`

export const STOCK_READY: Stock = {
  generated_at: '2026-12-07T12:40:00Z',
  value: {
    as_of: '2026-12-07T12:40:00Z',
    total_value: '48000.00',
    items_with_balance: 40,
    items_without_cost: 2,
    last_complete_count: { execution_id: CONTEXT_8_CYCLES.cycles[0].execution_id, code: 'CT-0082', cut_at: '2026-11-29T07:00:00Z', day: '2026-11-29' },
    categories: [
      { category_id: CATEGORY_ID(1), name: 'Proteínas', value: '16800.00', share_percent: '35.0', items_with_balance: 10, items_without_cost: 1 },
      { category_id: CATEGORY_ID(2), name: 'Laticínios', value: '12000.00', share_percent: '25.0', items_with_balance: 8, items_without_cost: 0 },
      { category_id: CATEGORY_ID(3), name: 'Mercearia', value: '9600.00', share_percent: '20.0', items_with_balance: 12, items_without_cost: 0 },
      { category_id: CATEGORY_ID(4), name: 'Bebidas', value: '6000.00', share_percent: '12.5', items_with_balance: 6, items_without_cost: 1 },
      { category_id: CATEGORY_ID(5), name: 'Outros', value: '3600.00', share_percent: '7.5', items_with_balance: 4, items_without_cost: 0 },
    ],
  },
  below_minimum: { total: 12, out_of_stock: 4, below_minimum_with_balance: 8 },
  expiry: { as_of: '2026-12-07T12:40:00Z', expired: 1, within_24h: 2, in_2_to_3_days: 3, expiring_total: 5 },
}

export const STOCK_EMPTY: Stock = {
  generated_at: '2026-12-07T12:40:00Z',
  value: { as_of: '2026-12-07T12:40:00Z', total_value: '0.00', items_with_balance: 0, items_without_cost: 0, last_complete_count: null, categories: [] },
  below_minimum: { total: 0, out_of_stock: 0, below_minimum_with_balance: 0 },
  expiry: { as_of: '2026-12-07T12:40:00Z', expired: 0, within_24h: 0, in_2_to_3_days: 0, expiring_total: 0 },
}

// Sales and menu (Dashboard 04 §5): with sales in a cycle, and with uses_sales but no sale in the cycle.
import type { SalesMenu } from './schemas/sales-menu.schema'

const RECIPE = (n: number) => `4c5d6e7f-8091-4a2b-9c3d-00000000000${n}`

const MENU_ROWS = [
  { recipe_id: RECIPE(1), code: 'F-012', name: 'Risoto de cogumelos', category_name: 'Massas', cost_per_portion: '18.40', menu_price: '45.00', profit: '26.60', cmv_percent: '40.9', health: 'alert' as const, missing_cost: false },
  { recipe_id: RECIPE(2), code: 'F-007', name: 'Picanha na chapa', category_name: 'Carnes', cost_per_portion: '24.10', menu_price: '69.00', profit: '44.90', cmv_percent: '34.9', health: 'balanced' as const, missing_cost: true },
  { recipe_id: RECIPE(3), code: 'F-003', name: 'Salada caesar', category_name: 'Entradas', cost_per_portion: '6.20', menu_price: '28.00', profit: '21.80', cmv_percent: '22.1', health: 'profitable' as const, missing_cost: false },
]

const PERFORMANCE_TOP = [
  { rank: 1, kind: 'recipe' as const, target_id: RECIPE(1), name: 'Risoto de cogumelos', quantity: '96.000' },
  { rank: 2, kind: 'recipe' as const, target_id: RECIPE(2), name: 'Picanha na chapa', quantity: '72.500' },
  { rank: 3, kind: 'resale_item' as const, target_id: RECIPE(3), name: 'Refrigerante lata', quantity: '60.000' },
]

export const SALES_MENU_READY: SalesMenu = {
  generated_at: '2026-12-07T12:40:00Z',
  cycle: CONTEXT_8_CYCLES.cycles[0],
  uses_sales: true,
  category: 'all',
  category_options: [{ id: '9a0b1c2d-3e4f-4a5b-8c6d-000000000001', name: 'Carnes' }],
  performance: {
    state: 'ready',
    coverage: { covered_days: 7, days: 7, gaps: [], missing_days: [] },
    counted_postings: 7,
    left_out_postings: 0,
    total_groups: 3,
    top: PERFORMANCE_TOP,
    bottom: [],
    dishes_without_sales: 0,
  },
  menu_costs: { total_dishes: 3, missing_cost_count: 1, dishes: MENU_ROWS },
}

/** Uses sales, but no sale in the cycle (frame P2-A): the cardápio takes the whole row. */
export const SALES_MENU_NO_SALES: SalesMenu = {
  ...SALES_MENU_READY,
  performance: { ...SALES_MENU_READY.performance!, state: 'no_sales', coverage: null, top: [], total_groups: 0, dishes_without_sales: null },
}

/** Never sold: no performance block (decision 42), the menu takes the whole row. */
export const SALES_MENU_NEVER_SOLD: SalesMenu = { ...SALES_MENU_READY, uses_sales: false, performance: null }

// Production and count (Dashboard 05 §5): ready, and the empty answer (no order, no closing).
import type { ProductionCount } from './schemas/production-count.schema'

export const PRODUCTION_COUNT_READY: ProductionCount = {
  generated_at: '2026-12-07T12:40:00Z',
  yield: {
    state: 'ready',
    cycle: CONTEXT_8_CYCLES.cycles[0],
    total: 20,
    below_planned: 7,
    low: 2,
    slightly_below: 5,
    on_target: 13,
  },
  reliability: {
    state: 'ready',
    closing: { execution_id: CONTEXT_8_CYCLES.cycles[0].execution_id, code: 'CT-0082', cut_at: '2026-11-29T07:00:00Z', day: '2026-11-29' },
    surplus_value: '320.00',
    counted_items: 58,
    cost_missing_items: 2,
  },
}

export const PRODUCTION_COUNT_EMPTY: ProductionCount = {
  generated_at: '2026-12-07T12:40:00Z',
  yield: { state: 'no_orders', cycle: CONTEXT_8_CYCLES.cycles[0], total: 0, below_planned: 0, low: 0, slightly_below: 0, on_target: 0 },
  reliability: { state: 'no_closing', closing: null, surplus_value: null, counted_items: 0, cost_missing_items: 0 },
}

// Purchases and pendings (Dashboard 06 §5): with purchases and pendings, and with nothing to do.
import type { PurchasesPending } from './schemas/purchases-pending.schema'

const ITEM = (n: number) => `6e7f8091-a2b3-4c4d-8e5f-00000000000${n}`

export const PURCHASES_READY: PurchasesPending = {
  generated_at: '2026-12-07T12:40:00Z',
  purchases: {
    state: 'ready',
    cycle: CONTEXT_8_CYCLES.cycles[0],
    is_last_cycle: true,
    total_value: '21000.00',
    items_with_purchases: 14,
    top: [
      { rank: 1, stock_item_id: ITEM(1), name: 'Filé mignon', unit: 'kg', value: '4200.00', share_percent: '20.0' },
      { rank: 2, stock_item_id: ITEM(2), name: 'Queijo parmesão', unit: 'kg', value: '2100.00', share_percent: '10.0' },
    ],
  },
  pendings: {
    as_of: '2026-12-07T12:40:00Z',
    items_out_of_stock: 4,
    lots_expired: 1,
    counts_awaiting_validation: 0,
    counts_overdue: 2,
    items_without_cost: 0,
    incomplete_closing: { execution_id: CONTEXT_8_CYCLES.cycles[1].execution_id, code: 'CT-0081', missing_items: 1 },
    total: 4,
  },
}

export const PURCHASES_EMPTY: PurchasesPending = {
  generated_at: '2026-12-07T12:40:00Z',
  purchases: { state: 'no_purchases', cycle: CONTEXT_8_CYCLES.cycles[0], is_last_cycle: true, total_value: '0.00', items_with_purchases: 0, top: [] },
  pendings: {
    as_of: '2026-12-07T12:40:00Z',
    items_out_of_stock: 0,
    lots_expired: 0,
    counts_awaiting_validation: 0,
    counts_overdue: 0,
    items_without_cost: 0,
    incomplete_closing: null,
    total: 0,
  },
}
