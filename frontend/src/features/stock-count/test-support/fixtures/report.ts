// Answers of the stock-count API for tests and stories (fictitious names): the report of the count
// (Stock-Count 21).
import type { CountReport, ReportItem } from '@/features/stock-count/schemas/report.schema'
import type { ExecutionListEntry, ResultItem, ResultSummary } from '@/features/stock-count/types'
import { CYCLE_CT0041 } from './cmv'
import { execution, ITEM_GROUP_OPTIONS } from './overview'
import { RESULT_SUMMARY, resultItem } from './review'

export function reportItem(overrides: Partial<ReportItem> = {}): ReportItem {
  return {
    item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d', name: 'Filé mignon' },
    stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d4e',
    kind: 'raw',
    unit: 'kg',
    use: 'direct',
    window_start: '2026-11-22T13:40:00Z',
    window_end: '2026-11-29T13:48:00Z',
    real: '9',
    real_value: '540.00',
    estimated: '0',
    estimated_value: '0.00',
    expected: '6',
    expected_value: '360.00',
    sales_gaps: [],
    losses: '0.5',
    losses_value: '30.00',
    unexplained: '2.5',
    unexplained_value: '150.00',
    unexplained_percent: '27.78',
    band: 'red',
    judged: true,
    semi: null,
    cost_missing: false,
    ...overrides,
  }
}

/** G01: a closed week, raw items of each class and band, a semi-prepared one and a return not found. */
export const REPORT: CountReport = {
  execution: { id: 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e', code: 'CT-0031' },
  cut_at: '2026-11-29T13:48:00Z',
  completeness: 'complete',
  missing_items: 0,
  cycle: CYCLE_CT0041,
  cycle_status: 'closed',
  items: [
    reportItem(),
    reportItem({
      item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c31', name: 'Tomate italiano' },
      stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d41',
      use: 'sub_recipe_only',
      real: '14',
      real_value: '112.00',
      estimated: '8',
      estimated_value: '64.00',
      expected: '5.6',
      expected_value: '44.80',
      losses: '0',
      losses_value: '0.00',
      unexplained: '0.4',
      unexplained_value: '3.20',
      unexplained_percent: '2.86',
      band: 'green',
    }),
    reportItem({
      item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c32', name: 'Alface americana' },
      stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d42',
      unit: 'un',
      window_start: null,
      real: '4',
      real_value: '18.00',
      expected: null,
      expected_value: null,
      sales_gaps: ['missing_days'],
      losses: '1',
      losses_value: '4.50',
      unexplained: null,
      unexplained_value: null,
      unexplained_percent: null,
      band: null,
      judged: false,
    }),
    reportItem({
      item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c33', name: 'Manjericão' },
      stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d43',
      real: '0.3',
      real_value: '12.00',
      expected: '0.1',
      expected_value: '4.00',
      losses: '0.5',
      losses_value: '20.00',
      unexplained: '-0.3',
      unexplained_value: '-12.00',
      unexplained_percent: '-100',
      band: 'amber',
    }),
    reportItem({
      item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c34', name: 'Molho de Tomate Rústico' },
      stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d44',
      kind: 'semi_prepared',
      use: 'sub_recipe_only',
      real: '4',
      real_value: '51.20',
      estimated: '1',
      estimated_value: '12.80',
      expected: '2',
      expected_value: '25.60',
      losses: '0',
      losses_value: '0.00',
      unexplained: '0.5',
      unexplained_value: '6.40',
      unexplained_percent: '14.3',
      band: 'amber',
      semi: { read: '3.5', without_reading: '0.5', discarded: '0', surplus: '0' },
    }),
  ],
  returns_not_found: [{ returned_by_name: 'João Ferreira', item: { id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d44', name: 'Molho de Tomate Rústico' }, labels: 1, quantity: '0.5' }],
}

/** G02: a partial count; it does not close a cycle. */
export const PARTIAL_REPORT: CountReport = {
  ...REPORT,
  completeness: 'partial',
  missing_items: 4,
  cycle: null,
  cycle_status: 'not_a_closing',
}

// --- the tab "Contagem" (Stock-Count 67) -----------------------------------------------------------

const uuid = (prefix: string, n: number) => `${prefix}-0000-4000-8000-${String(n).padStart(12, '0')}`
const DRY = { id: ITEM_GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos' }
const DRINKS = { id: ITEM_GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão' }
const MEATS = { id: ITEM_GROUP_OPTIONS[2]!.id, name: 'Carnes e Aves' }

type Line = [name: string, category: string, groups: ResultItem['groups'], unit: string, difference: string, value: string | null, recounts?: number]

/** Counted items of three groups: one in two groups, one without cost, two recounted. */
const LINES: Line[] = [
  ['Filé mignon', 'Carnes', [MEATS], 'kg', '-2.500', '-150.00', 1],
  ['Vodka Importada 1 L', 'Destilados', [DRINKS], 'un', '-4.000', '-126.90'],
  ['Cerveja Long Neck 355 ml', 'Bebidas', [DRINKS], 'un', '-7.000', '-87.50'],
  ['Azeite extravirgem 500 ml', 'Mercearia', [DRY, MEATS], 'un', '-1.000', '-32.00'],
  ['Refrigerante Cola Lata 350 ml', 'Bebidas', [DRINKS], 'un', '3.000', '38.00'],
  ['Peito de frango', 'Carnes', [MEATS], 'kg', '1.200', '21.60', 2],
  ['Molho de Pimenta Artesanal', 'Preparos', [DRY], 'kg', '2.300', null],
  ['Arroz agulhinha', 'Mercearia', [DRY], 'kg', '0.000', '0.00'],
  ['Suco Integral de Laranja 1 L', 'Bebidas', [DRINKS], 'un', '0.000', '0.00'],
  ['Guardanapo', 'Descartáveis', [DRY], 'un', '0.000', '0.00'],
]
export const COUNT_REPORT_ITEMS: ResultItem[] = LINES.map(([name, category, groups, unit, difference, value, recounts = 0], index) =>
  resultItem({
    id: uuid('1a2b3c4d', index),
    position: index + 1,
    item: { id: uuid('2b3c4d5e', index), name, sku: null, category, kind: 'raw', unit },
    groups,
    difference,
    estimated_value: value,
    cost_missing: value === null,
    recount_count: recounts,
  }),
)
export const COUNT_REPORT_SUMMARY: ResultSummary = {
  ...RESULT_SUMMARY,
  items_total: 10,
  items_counted: 10,
  items_excluded: 0,
  items_with_difference: 7,
  shortage_count: 4,
  surplus_count: 3,
  accuracy: '30.00',
  items_without_difference: 3,
  shortage_value: '-396.40',
  surplus_value: '59.60',
  net_value: '-336.80',
  items_without_cost: 1,
}

/** A validated count of the history; `day` is its day of November 2026. */
export function validatedCount(day: number, accuracy: string | null, overrides: Partial<ExecutionListEntry> = {}): ExecutionListEntry {
  const at = `2026-11-${String(day).padStart(2, '0')}T13:00:00Z`
  return execution({
    id: uuid('3c4d5e6f', day),
    code: `CT-00${String(day).padStart(2, '0')}`,
    name: `Estoque geral ${day}`,
    display_name: `Estoque geral ${day}`,
    kind: 'closing',
    status: 'completed',
    completeness: 'complete',
    created_at: at,
    submitted_at: at,
    cut_at: at,
    validated_at: at,
    accuracy,
    ...overrides,
  })
}
