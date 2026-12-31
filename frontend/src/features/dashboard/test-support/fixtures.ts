// The November of the example the user approved (ESPECIFICACAO-DO-MODULO §10), as the API answers it: recorded from
// the backend world of Dashboard 06, with ids made stable. Only tests and stories import this file.
import type { Cmv, DishChart, DishRow, ItemRow, Paginated, Periods, PriceRow, Purchases, SupplierRow } from '../types'

const id = (n: number): string => `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`

/** Two complete cycles in November and one in October. */
export const NOVEMBER_PERIODS: Periods = {
  selected: {
    period: 'month',
    stage: 'closed',
    first_month: '2026-11',
    last_month: '2026-11',
    year: null,
    start_day: '2026-10-26',
    end_day: '2026-12-03',
    cycles: 2,
    first_count: { id: id(1), code: 'CT-0002', day: '2026-10-26' },
    last_count: { id: id(2), code: 'CT-0004', day: '2026-12-03' },
    excluded: [],
  },
  last_cycle: { cycles: 1, start_day: '2026-11-09', end_day: '2026-12-03' },
  last_3_cycles: { cycles: 3, start_day: '2026-10-12', end_day: '2026-12-03' },
  months: [{ month: '2026-11', cycles: 2, excluded_cycles: 0 }, { month: '2026-10', cycles: 1, excluded_cycles: 0 }],
  last_3_months: { first_month: '2026-09', last_month: '2026-11', cycles: 3 },
  years: [{ year: 2026, cycles: 3 }],
  open_since: '2026-12-03',
  counts: [
    { id: id(2), code: 'CT-0004', day: '2026-12-03', complete: true, closes_cycle: true },
    { id: id(3), code: 'CT-0003', day: '2026-11-09', complete: true, closes_cycle: true },
    { id: id(1), code: 'CT-0002', day: '2026-10-26', complete: true, closes_cycle: true },
    { id: id(4), code: 'CT-0001', day: '2026-10-12', complete: true, closes_cycle: false },
  ],
}

/** Everything that comes from the cycles, with complete sales. */
export const NOVEMBER_CMV: Cmv = {
  summary: { cmv: '43100.00', stock_value: '20500.00', purchases_value: '43400.00', losses_value: '1500.00' },
  stock: {
    count: { id: id(2), code: 'CT-0004', day: '2026-12-03' },
    total: '20500.00',
    groups: [
      { group: { id: id(5), name: 'Carnes', kind: 'regular', color_position: 1 }, value: '7400.00', percent: '36.1' },
      { group: { id: id(6), name: 'Bebidas', kind: 'regular', color_position: 2 }, value: '4500.00', percent: '22.0' },
      { group: { id: id(7), name: 'Secos', kind: 'regular', color_position: 5 }, value: '3300.00', percent: '16.1' },
      { group: { id: id(8), name: 'Hortifrúti', kind: 'regular', color_position: 3 }, value: '2100.00', percent: '10.2' },
      { group: { id: id(9), name: 'Laticínios', kind: 'regular', color_position: 4 }, value: '2100.00', percent: '10.2' },
      { group: { id: id(10), name: 'Preparos', kind: 'preparations', color_position: null }, value: '1100.00', percent: '5.4' },
    ],
  },
  path: { sales: '29600.00', production: '9300.00', losses: '1500.00', adjustments: '0.00', unexplained: '2700.00', total: '43100.00' },
  losses: {
    total: '1500.00',
    causes: [
      { cause: 'spoiled', value: '520.00' },
      { cause: 'prep_error', value: '340.00' },
      { cause: 'unknown', value: '220.00' },
      { cause: 'dropped', value: '210.00' },
      { cause: 'other', value: '130.00' },
      { cause: 'contamination', value: '80.00' },
    ],
  },
  groups: {
    rows: [
      {
        opening_value: '7700.00',
        purchases_value: '19400.00',
        initial_balance_value: '0.00',
        cost_adjustments_value: '0.00',
        outside_change_value: '0.00',
        produced_value: null,
        left_value: null,
        closing_value: '7400.00',
        cmv: '19700.00',
        cmv_percent: '45.7',
        group: { id: id(5), name: 'Carnes', kind: 'regular', color_position: 1 },
        items: 3,
        in_block: true,
      },
      {
        opening_value: '4100.00',
        purchases_value: '7600.00',
        initial_balance_value: '0.00',
        cost_adjustments_value: '0.00',
        outside_change_value: '0.00',
        produced_value: null,
        left_value: null,
        closing_value: '4500.00',
        cmv: '7200.00',
        cmv_percent: '16.7',
        group: { id: id(6), name: 'Bebidas', kind: 'regular', color_position: 2 },
        items: 2,
        in_block: true,
      },
      {
        opening_value: '1900.00',
        purchases_value: '6800.00',
        initial_balance_value: '0.00',
        cost_adjustments_value: '0.00',
        outside_change_value: '0.00',
        produced_value: null,
        left_value: null,
        closing_value: '2100.00',
        cmv: '6600.00',
        cmv_percent: '15.3',
        group: { id: id(8), name: 'Hortifrúti', kind: 'regular', color_position: 3 },
        items: 2,
        in_block: true,
      },
      {
        opening_value: '2100.00',
        purchases_value: '5900.00',
        initial_balance_value: '0.00',
        cost_adjustments_value: '0.00',
        outside_change_value: '0.00',
        produced_value: null,
        left_value: null,
        closing_value: '2100.00',
        cmv: '5900.00',
        cmv_percent: '13.7',
        group: { id: id(9), name: 'Laticínios', kind: 'regular', color_position: 4 },
        items: 2,
        in_block: true,
      },
      {
        opening_value: '3100.00',
        purchases_value: '3700.00',
        initial_balance_value: '0.00',
        cost_adjustments_value: '0.00',
        outside_change_value: '0.00',
        produced_value: null,
        left_value: null,
        closing_value: '3300.00',
        cmv: '3500.00',
        cmv_percent: '8.1',
        group: { id: id(7), name: 'Secos', kind: 'regular', color_position: 5 },
        items: 2,
        in_block: true,
      },
      {
        opening_value: '1300.00',
        purchases_value: '0.00',
        initial_balance_value: '0.00',
        cost_adjustments_value: '0.00',
        outside_change_value: '0.00',
        produced_value: '9100.00',
        left_value: '9300.00',
        closing_value: '1100.00',
        cmv: '200.00',
        cmv_percent: '0.5',
        group: { id: id(10), name: 'Preparos', kind: 'preparations', color_position: null },
        items: 1,
        in_block: true,
      },
    ],
    others: null,
    total: {
      opening_value: '20200.00',
      purchases_value: '43400.00',
      initial_balance_value: '0.00',
      cost_adjustments_value: '0.00',
      outside_change_value: '0.00',
      produced_value: null,
      left_value: null,
      closing_value: '20500.00',
      cmv: '43100.00',
      cmv_percent: '100.0',
    },
    outside: [
      {
        group: { id: id(11), name: 'Limpeza', kind: 'regular', color_position: 6 },
        counts_in_cmv: false,
        purchases_value: '2300.00',
      },
    ],
    outside_purchases_value: '2300.00',
  },
  sales: {
    status: 'complete',
    cycles: 2,
    cycles_with_quantities: 2,
    cycles_with_revenue: 2,
    reasons: [],
    missing_days: [],
    missing_days_count: 0,
    unconfirmed_closings: [],
    crossing_postings: [],
    overlaps: [],
    postings_without_value: [],
    postings_incomplete_value: [],
    ignored_products: 0,
    missing_cost_products: 0,
  },
  results: {
    chart_by: 'cycle',
    chart_unit: 'percent',
    cycles: [
      {
        cmv_percent: null,
        forecast_percent: null,
        above_forecast_percent: null,
        count: { id: id(1), code: 'CT-0002', day: '2026-10-26' },
        start_day: '2026-10-12',
        end_day: '2026-10-26',
        days: 14,
        month: '2026-10',
        previous: true,
        excluded: false,
        missing_at: null,
        stock_value: '20200.00',
        cmv: '50.00',
        sales: {
          start: '2026-10-13',
          end: '2026-10-26',
          reasons: ['missing_days'],
          unconfirmed_closings: [],
          missing_days: [{ start: '2026-10-13', end: '2026-10-26' }],
          crossing_postings: [],
          overlaps: [],
          postings_without_value: [],
          postings_incomplete_value: [],
          covered_percent: null,
        },
      },
      {
        cmv_percent: '31.7',
        forecast_percent: '29.1',
        above_forecast_percent: '8.2',
        count: { id: id(3), code: 'CT-0003', day: '2026-11-09' },
        start_day: '2026-10-26',
        end_day: '2026-11-09',
        days: 14,
        month: '2026-11',
        previous: false,
        excluded: false,
        missing_at: null,
        stock_value: '19600.00',
        cmv: '15900.00',
        sales: {
          start: '2026-10-27',
          end: '2026-11-09',
          reasons: [],
          unconfirmed_closings: [],
          missing_days: [],
          crossing_postings: [],
          overlaps: [],
          postings_without_value: [],
          postings_incomplete_value: [],
          covered_percent: '100.0',
        },
      },
      {
        cmv_percent: '32.2',
        forecast_percent: '28.8',
        above_forecast_percent: '10.7',
        count: { id: id(2), code: 'CT-0004', day: '2026-12-03' },
        start_day: '2026-11-09',
        end_day: '2026-12-03',
        days: 24,
        month: '2026-11',
        previous: false,
        excluded: false,
        missing_at: null,
        stock_value: '20500.00',
        cmv: '27200.00',
        sales: {
          start: '2026-11-10',
          end: '2026-12-03',
          reasons: [],
          unconfirmed_closings: [],
          missing_days: [],
          crossing_postings: [],
          overlaps: [],
          postings_without_value: [],
          postings_incomplete_value: [],
          covered_percent: '100.0',
        },
      },
    ],
    months: [],
    total: {
      cmv_percent: '32.0',
      forecast_percent: '28.9',
      above_forecast_percent: '9.8',
      cycles: 2,
      stock_value: '20500.00',
      cmv: '43100.00',
      cycles_with_revenue: 2,
      cycles_with_quantities: 2,
    },
  },
}

/** The same month with the comparison with the sales off. */
export const NOVEMBER_CMV_WITHOUT_SALES: Cmv = {
  ...NOVEMBER_CMV,
  path: { sales: null, production: '9300.00', losses: '1500.00', adjustments: '0.00', unexplained: '32300.00', total: '43100.00' },
  sales: {
    status: 'off',
    cycles: 2,
    cycles_with_quantities: 0,
    cycles_with_revenue: 0,
    reasons: [],
    missing_days: [],
    missing_days_count: 0,
    unconfirmed_closings: [],
    crossing_postings: [],
    overlaps: [],
    postings_without_value: [],
    postings_incomplete_value: [],
    ignored_products: 0,
    missing_cost_products: 0,
  },
  results: {
    chart_by: 'cycle',
    chart_unit: 'money',
    cycles: [
      {
        cmv_percent: null,
        forecast_percent: null,
        above_forecast_percent: null,
        count: { id: id(1), code: 'CT-0002', day: '2026-10-26' },
        start_day: '2026-10-12',
        end_day: '2026-10-26',
        days: 14,
        month: '2026-10',
        previous: true,
        excluded: false,
        missing_at: null,
        stock_value: '20200.00',
        cmv: '50.00',
        sales: null,
      },
      {
        cmv_percent: null,
        forecast_percent: null,
        above_forecast_percent: null,
        count: { id: id(3), code: 'CT-0003', day: '2026-11-09' },
        start_day: '2026-10-26',
        end_day: '2026-11-09',
        days: 14,
        month: '2026-11',
        previous: false,
        excluded: false,
        missing_at: null,
        stock_value: '19600.00',
        cmv: '15900.00',
        sales: null,
      },
      {
        cmv_percent: null,
        forecast_percent: null,
        above_forecast_percent: null,
        count: { id: id(2), code: 'CT-0004', day: '2026-12-03' },
        start_day: '2026-11-09',
        end_day: '2026-12-03',
        days: 24,
        month: '2026-11',
        previous: false,
        excluded: false,
        missing_at: null,
        stock_value: '20500.00',
        cmv: '27200.00',
        sales: null,
      },
    ],
    months: [],
    total: {
      cmv_percent: null,
      forecast_percent: null,
      above_forecast_percent: null,
      cycles: 2,
      stock_value: '20500.00',
      cmv: '43100.00',
      cycles_with_revenue: 0,
      cycles_with_quantities: 0,
    },
  },
}

/** The five dishes, with the quantities of two cycles. */
export const NOVEMBER_CHART: DishChart = {
  source: 'sales',
  cycles: 2,
  cycles_with_sales: 2,
  dishes: [
    {
      kind: 'dish',
      id: id(12),
      name: 'Salada Caesar',
      cost: '8.10',
      cmv_percent: '23.8',
      health: 'profitable',
      sold: '198.000',
      estimated: false,
      issue: null,
    },
    {
      kind: 'dish',
      id: id(13),
      name: 'Hambúrguer da casa',
      cost: '11.20',
      cmv_percent: '28.7',
      health: 'balanced',
      sold: '286.000',
      estimated: false,
      issue: null,
    },
    {
      kind: 'dish',
      id: id(14),
      name: 'Filé à parmegiana',
      cost: '21.50',
      cmv_percent: '34.7',
      health: 'balanced',
      sold: '312.000',
      estimated: false,
      issue: null,
    },
    {
      kind: 'dish',
      id: id(15),
      name: 'Risoto de camarão',
      cost: '27.40',
      cmv_percent: '34.7',
      health: 'balanced',
      sold: '121.000',
      estimated: false,
      issue: null,
    },
    {
      kind: 'dish',
      id: id(16),
      name: 'Picanha na chapa',
      cost: '38.00',
      cmv_percent: '38.8',
      health: 'alert',
      sold: '148.000',
      estimated: false,
      issue: null,
    },
  ],
  dishes_total: 5,
  out_of_chart: 0,
}

/** Without sales: the cost and the price of the recipes of today. */
export const NOVEMBER_CHART_WITHOUT_SALES: DishChart = {
  ...NOVEMBER_CHART,
  source: 'recipes',
  cycles_with_sales: 0,
  dishes: NOVEMBER_CHART.dishes.map((dish) => ({ ...dish, sold: null })),
}

export const NOVEMBER_PURCHASES: Purchases = {
  prices: {
    comparison: { kind: 'previous_period', cycles: 0, first_month: '2026-10', last_month: '2026-10', year: null, before_day: null },
    rows: [
      {
        item: { id: id(17), name: 'Filé mignon' },
        unit: 'kg',
        previous_price: '62.0000',
        price: '67.0000',
        change_percent: '8.1',
        quantity: '84.000',
        difference: '420.00',
        previous_date: null,
      },
      {
        item: { id: id(18), name: 'Muçarela' },
        unit: 'kg',
        previous_price: '34.5000',
        price: '38.0000',
        change_percent: '10.1',
        quantity: '60.000',
        difference: '210.00',
        previous_date: null,
      },
      {
        item: { id: id(19), name: 'Tomate' },
        unit: 'kg',
        previous_price: '6.2000',
        price: '8.1000',
        change_percent: '30.6',
        quantity: '95.000',
        difference: '180.50',
        previous_date: null,
      },
    ],
    total_items: 3,
  },
  suppliers: {
    total: '43400.00',
    rows: [
      {
        supplier: { id: id(20), name: 'Boi Bom' },
        purchases_value: '17200.00',
        percent: '39.6',
        overpaid_value: null,
        overpaid_items: [],
        overpaid_items_total: 0,
      },
      {
        supplier: { id: id(21), name: 'Distribuidora Norte' },
        purchases_value: '7600.00',
        percent: '17.5',
        overpaid_value: '0.00',
        overpaid_items: [],
        overpaid_items_total: 0,
      },
      {
        supplier: { id: id(22), name: 'Hortifrúti Serra' },
        purchases_value: '6800.00',
        percent: '15.7',
        overpaid_value: null,
        overpaid_items: [],
        overpaid_items_total: 0,
      },
      {
        supplier: { id: id(23), name: 'Laticínios Vale' },
        purchases_value: '5100.00',
        percent: '11.8',
        overpaid_value: '120.00',
        overpaid_items: [
          {
            item: { id: id(18), name: 'Muçarela' },
            unit: 'kg',
            supplier: { id: id(23), name: 'Laticínios Vale' },
            price: '39.0000',
            quantity: '40.000',
            purchases: 1,
            reference_supplier: { id: id(21), name: 'Distribuidora Norte' },
            reference_price: '36.0000',
            reference_date: null,
            overpaid_value: '120.00',
          },
        ],
        overpaid_items_total: 1,
      },
      {
        supplier: { id: id(24), name: 'Casa dos Grãos' },
        purchases_value: '2600.00',
        percent: '6.0',
        overpaid_value: null,
        overpaid_items: [],
        overpaid_items_total: 0,
      },
    ],
    others: { suppliers: 3, purchases_value: '2200.00', percent: '5.1' },
    without_supplier: { suppliers: 0, purchases_value: '1900.00', percent: '4.4' },
    overpaid_value: '120.00',
    overpaid_items_total: 1,
    top_overpaid: {
      item: { id: id(18), name: 'Muçarela' },
      unit: 'kg',
      supplier: { id: id(23), name: 'Laticínios Vale' },
      price: '39.0000',
      quantity: '40.000',
      purchases: 1,
      reference_supplier: { id: id(21), name: 'Distribuidora Norte' },
      reference_price: '36.0000',
      reference_date: null,
      overpaid_value: '120.00',
    },
  },
}

/** The five prices of frame 1: the three of the example, and two more. */
export const FIVE_PRICES: NonNullable<Purchases['prices']> = {
  ...NOVEMBER_PURCHASES.prices!,
  rows: [
    ...NOVEMBER_PURCHASES.prices!.rows,
    { item: { id: id(31), name: 'Camarão médio' }, unit: 'kg', previous_price: '78.0000', price: '82.0000', change_percent: '5.1', quantity: '36.000', difference: '144.00', previous_date: null },
    { item: { id: id(32), name: 'Batata' }, unit: 'kg', previous_price: '4.8000', price: '5.6000', change_percent: '16.7', quantity: '110.000', difference: '88.00', previous_date: null },
  ],
  total_items: 24,
}

/** The items of "Carnes". */
export const MEAT_ITEMS: Paginated<ItemRow> = {
  data: [
    {
      opening_value: '4700.00',
      purchases_value: '12572.00',
      initial_balance_value: '0.00',
      cost_adjustments_value: '0.00',
      outside_change_value: '0.00',
      produced_value: null,
      left_value: null,
      closing_value: '4400.00',
      cmv: '12872.00',
      cmv_percent: '29.9',
      item: { id: id(25), name: 'Costela' },
      group: { id: id(5), name: 'Carnes', kind: 'regular', color_position: 1 },
    },
    {
      opening_value: '3000.00',
      purchases_value: '5628.00',
      initial_balance_value: '0.00',
      cost_adjustments_value: '0.00',
      outside_change_value: '0.00',
      produced_value: null,
      left_value: null,
      closing_value: '3000.00',
      cmv: '5628.00',
      cmv_percent: '13.1',
      item: { id: id(17), name: 'Filé mignon' },
      group: { id: id(5), name: 'Carnes', kind: 'regular', color_position: 1 },
    },
    {
      opening_value: '0.00',
      purchases_value: '1200.00',
      initial_balance_value: '0.00',
      cost_adjustments_value: '0.00',
      outside_change_value: '0.00',
      produced_value: null,
      left_value: null,
      closing_value: '0.00',
      cmv: '1200.00',
      cmv_percent: '2.8',
      item: { id: id(26), name: 'Frango' },
      group: { id: id(5), name: 'Carnes', kind: 'regular', color_position: 1 },
    },
  ],
  meta: { page: 1, page_size: 5, total_items: 3, total_pages: 1 },
}

/** Since the count of 03/12: no CMV yet. */
export const OPEN_PERIODS: Periods = { ...NOVEMBER_PERIODS, selected: {
  period: 'open',
  stage: 'open',
  first_month: null,
  last_month: null,
  year: null,
  start_day: '2026-12-03',
  end_day: '2026-12-31',
  cycles: 0,
  first_count: { id: id(2), code: 'CT-0004', day: '2026-12-03' },
  last_count: { id: id(2), code: 'CT-0004', day: '2026-12-03' },
  excluded: [],
} }

export const OPEN_CMV: Cmv = {
  summary: { cmv: null, stock_value: '20500.00', purchases_value: '0.00', losses_value: '0.00' },
  stock: NOVEMBER_CMV.stock,
  path: null,
  losses: { total: '0.00', causes: [] },
  groups: null,
  sales: null,
  results: null,
}

/** A month without a complete cycle. */
export const EMPTY_PERIODS: Periods = { ...NOVEMBER_PERIODS, selected: {
  period: 'month',
  stage: 'empty',
  first_month: '2026-09',
  last_month: '2026-09',
  year: null,
  start_day: null,
  end_day: null,
  cycles: 0,
  first_count: null,
  last_count: null,
  excluded: [],
} }

type Results = NonNullable<Cmv['results']>
const cycle = (
  n: number, start_day: string, end_day: string, stock_value: string, cmv: string, cmv_percent: string, forecast_percent: string, above: string, previous = false,
): Results['cycles'][number] => ({
  ...NOVEMBER_CMV.results!.cycles[1]!, count: { id: id(40 + n), code: `CT-${String(n).padStart(4, '0')}`, day: end_day }, start_day, end_day,
  days: Math.round((Date.parse(end_day) - Date.parse(start_day)) / 86_400_000), month: end_day === '2026-12-03' ? '2026-11' : end_day.slice(0, 7), previous,
  stock_value, cmv, cmv_percent, forecast_percent, above_forecast_percent: above, sales: { ...NOVEMBER_CMV.results!.cycles[2]!.sales!, start: start_day, end: end_day },
}) // prettier-ignore
const OCTOBER = (previous: boolean) => [
  cycle(12, '2026-09-28', '2026-10-12', '19800.00', '15200.00', '30.5', '28.1', '7.9', previous),
  cycle(15, '2026-10-12', '2026-10-26', '20200.00', '15600.00', '31.1', '28.4', '8.7', previous),
] // prettier-ignore
const NOVEMBER = [
  cycle(18, '2026-10-26', '2026-11-09', '19600.00', '15900.00', '31.7', '29.1', '8.2'),
  cycle(21, '2026-11-09', '2026-12-03', '20500.00', '27200.00', '32.2', '28.8', '10.7'),
] // prettier-ignore
const sum = (cycles: number, stock_value: string, cmv: string, cmv_percent: string, above_forecast_percent: string): Results['total'] => ({
  cycles, stock_value, cmv, cmv_percent, forecast_percent: '28.5', above_forecast_percent, cycles_with_revenue: cycles, cycles_with_quantities: cycles,
}) // prettier-ignore

/** The results of frame 1: November, after the two cycles of October. */
export const FOUR_CYCLES: Results = { ...NOVEMBER_CMV.results!, cycles: [...OCTOBER(true), ...NOVEMBER] }

/** The results of frame 3: three months, without a period before. */
export const THREE_MONTHS: Results = {
  chart_by: 'cycle',
  chart_unit: 'percent',
  cycles: [
    cycle(6, '2026-08-31', '2026-09-14', '19400.00', '14600.00', '30.4', '28.2', '7.2'),
    cycle(9, '2026-09-14', '2026-09-28', '19500.00', '14900.00', '30.6', '28.3', '7.5'),
    ...OCTOBER(false),
    ...NOVEMBER,
  ],
  months: [
    { ...sum(2, '19500.00', '29500.00', '30.5', '7.4'), month: '2026-09', previous: false },
    { ...sum(2, '20200.00', '30800.00', '30.8', '8.3'), month: '2026-10', previous: false },
    { ...sum(2, '20500.00', '43100.00', '32.0', '9.7'), month: '2026-11', previous: false },
  ],
  total: sum(6, '20500.00', '103400.00', '31.2', '8.6'),
}

/** The results of frame 5: the same cycles, without sales. */
export const FOUR_CYCLES_IN_MONEY: Results = {
  ...FOUR_CYCLES,
  chart_unit: 'money',
  cycles: FOUR_CYCLES.cycles.map((each) => ({ ...each, cmv_percent: null, forecast_percent: null, above_forecast_percent: null, sales: null })),
  total: NOVEMBER_CMV_WITHOUT_SALES.results!.total,
}

export const EMPTY_CMV: Cmv = {
  summary: { cmv: null, stock_value: null, purchases_value: null, losses_value: null },
  stock: null,
  path: null,
  losses: null,
  groups: null,
  sales: null,
  results: null,
}

export const EMPTY_PURCHASES: Purchases = { prices: null, suppliers: null }

const pageOf = <Row>(data: Row[], total_items: number): Paginated<Row> => ({
  data,
  meta: { page: 1, page_size: 20, total_items, total_pages: Math.ceil(total_items / 20) },
})

/** The first page of each "Ver todos". */
export const ALL_ITEMS: Paginated<ItemRow> = pageOf(MEAT_ITEMS.data, 186)
export const ALL_DISHES: Paginated<DishRow> = pageOf(
  [
    ...NOVEMBER_CHART.dishes,
    { ...NOVEMBER_CHART.dishes[0]!, id: id(61), name: 'Rodízio de massas', cost: '18.40', cmv_percent: null, health: null, sold: '64.000', issue: 'no_price' },
    { ...NOVEMBER_CHART.dishes[0]!, id: id(62), name: 'Torta de limão', cost: null, cmv_percent: null, health: null, sold: '38.000', issue: 'missing_cost' },
  ],
  84,
) // prettier-ignore
export const ALL_PRICES: Paginated<PriceRow> = pageOf(
  [
    ...FIVE_PRICES.rows,
    { item: { id: id(33), name: 'Arroz agulhinha' }, unit: 'kg', previous_price: '6.4000', price: '6.1000', change_percent: '-4.7', quantity: '90.000', difference: '-27.00', previous_date: '2026-09-12' },
  ],
  24,
) // prettier-ignore
export const ALL_SUPPLIERS: Paginated<SupplierRow> = pageOf(
  [
    ...NOVEMBER_PURCHASES.suppliers!.rows,
    { supplier: null, purchases_value: '1900.00', percent: '4.4', overpaid_value: null, overpaid_items: [], overpaid_items_total: 0 },
  ],
  9,
) // prettier-ignore
