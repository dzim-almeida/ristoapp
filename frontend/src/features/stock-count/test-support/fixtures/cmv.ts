// Answers of the stock-count API for tests and stories (fictitious names): the CMV by closed cycle
// (Stock-Count 30 and 32).
import type { CmvCycles, Cycle, CycleDetail, CycleSales, IncompleteCycle } from '@/features/stock-count/schemas/cmv.schema'

const cycleEnd = (id: string, code: string, cutAt: string, day: string) => ({ execution: { id, code }, cut_at: cutAt, day })
const noParts = { raw_counted: '0.00', semi_produced: '0.00', semi_out: '0.00', losses: '0.00', surpluses: '0.00', adjustments: '0.00', others: '0.00' }
const noComposition = { sales: null, unexplained: '0.00', production: '0.00', adjustments: '0.00', losses: '0.00', others: '0.00', surpluses: '0.00' }

export const CT0030_END = cycleEnd('d1e2f3a4-b5c6-4d7e-8f90-a1b2c3d4e5f6', 'CT-0030', '2026-11-09T01:41:00Z', '2026-11-08')
export const CT0036_END = cycleEnd('e2f3a4b5-c6d7-4e8f-9a01-b2c3d4e5f607', 'CT-0036', '2026-11-23T01:40:00Z', '2026-11-22')
export const CT0041_END = cycleEnd('b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e', 'CT-0041', '2026-11-30T01:48:00Z', '2026-11-29')
const CT0027_END = cycleEnd('f3a4b5c6-d7e8-4f90-8b12-c3d4e5f60718', 'CT-0027', '2026-11-02T01:35:00Z', '2026-11-01')

/** The cycle of the report G01i-1: opening 927,70 + entries 80,00 − closing 232,00 = 775,70. */
export const CYCLE_CT0041: Cycle = {
  start: CT0036_END,
  end: CT0041_END,
  total: '775.70',
  parts: { raw_counted: '755.50', semi_produced: '76.80', semi_out: '81.80', losses: '3.20', surpluses: '0.00', adjustments: '12.00', others: '0.00' },
  opening_value: '927.70',
  entries_value: '80.00',
  closing_value: '232.00',
  cost_adjustments_value: '0.00',
  stock_value: '1007.70',
  stock_cmv_percent: '77.0',
  composition: { ...noComposition, unexplained: '678.70', production: '81.80', adjustments: '12.00', losses: '3.20' },
  partial_counts: 0,
  revisions: [],
  revenue: null,
  cmv_percent: null,
  sales: null,
}

/** G03a: three closed cycles; the second had a partial count and the third was revised by a reversal. */
export const CYCLES: Cycle[] = [
  { ...CYCLE_CT0041, start: CT0027_END, end: CT0030_END, total: '689.40', parts: { ...noParts, raw_counted: '689.40' }, opening_value: '700.00', entries_value: '100.00', closing_value: '110.60', stock_value: '800.00', stock_cmv_percent: '86.2', composition: { ...noComposition, unexplained: '689.40' } },
  { ...CYCLE_CT0041, start: CT0030_END, end: CT0036_END, total: '1436.05', parts: { ...noParts, raw_counted: '1436.05' }, opening_value: '110.60', entries_value: '1400.00', closing_value: '74.55', stock_value: '1510.60', stock_cmv_percent: '95.1', composition: { ...noComposition, unexplained: '1436.05' }, partial_counts: 1 },
  {
    ...CYCLE_CT0041,
    total: '761.20',
    stock_cmv_percent: '75.5',
    composition: { ...CYCLE_CT0041.composition, unexplained: '664.20' },
    revisions: [{ kind: 'reversal', at: '2026-12-06T13:00:00Z', reason: 'Leitura lançada por engano', item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c30', name: 'Filé mignon' }, movement_type: 'label_use', value: '14.50' }],
  },
]

export const CMV_CYCLES: CmvCycles = { start: '2026-11-01', end: '2026-11-30', total: '2886.65', cycles: CYCLES, incomplete: [], sales: null }

export const INCOMPLETE_CYCLE: IncompleteCycle = { start: CT0041_END, end: cycleEnd('a4b5c6d7-e8f9-4a01-8c23-d4e5f6071829', 'CT-0044', '2026-12-07T01:50:00Z', '2026-12-06'), missing_items: 3 }

/** G06n: no closed cycle, one incomplete. */
export const CMV_EMPTY: CmvCycles = { start: '2026-11-30', end: '2026-12-06', total: null, cycles: [], incomplete: [INCOMPLETE_CYCLE], sales: null }

const cycleItem = (overrides: Partial<CycleDetail['items'][number]> = {}): CycleDetail['items'][number] => ({
  item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d40',
  name: 'Filé mignon',
  unit: 'kg',
  kind: 'raw',
  opening_value: '400.00',
  entries_value: '80.00',
  cost_adjustments_value: '0.00',
  closing_value: '120.00',
  cmv: '360.00',
  parts: { ...noParts, raw_counted: '360.00' },
  negative: false,
  ...overrides,
})

/** §10.6: items of the cycle, one of them with a surplus (negative CMV); the totals are the cycle's. */
export const CYCLE_DETAIL: CycleDetail = {
  ...CYCLE_CT0041,
  items: [
    cycleItem({ opening_value: '400.00', entries_value: '80.00', closing_value: '115.00', cmv: '365.00', parts: { ...noParts, raw_counted: '365.00' } }),
    cycleItem({ item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d41', name: 'Molho de Tomate Rústico', kind: 'semi_prepared', opening_value: '300.00', entries_value: '0.00', closing_value: '60.00', cmv: '240.00' }),
    cycleItem({ item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d42', name: 'Tomate italiano', opening_value: '217.70', entries_value: '0.00', closing_value: '42.00', cmv: '175.70' }),
    cycleItem({ item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d43', name: 'Manjericão', opening_value: '10.00', entries_value: '0.00', closing_value: '15.00', cmv: '-5.00', parts: { ...noParts, surpluses: '5.00' }, negative: true }),
  ],
}

/** Stock-Count 43: opening 4.060,00 + entries 0,00 − adjustment 510,00 − closing 2.850,00 = 700,00 (Stock-Count 42 §10). */
export const ADJUSTED_CYCLE: Cycle = {
  ...CYCLE_CT0041,
  total: '700.00',
  parts: { ...noParts, raw_counted: '700.00' },
  opening_value: '4060.00',
  entries_value: '0.00',
  closing_value: '2850.00',
  cost_adjustments_value: '-510.00',
  stock_value: '3550.00',
  stock_cmv_percent: '19.7',
  composition: { ...noComposition, unexplained: '700.00' },
}

/** The cycle above item by item: beef with its CMV, cheese only adjusted. */
export const ADJUSTED_CYCLE_DETAIL: CycleDetail = {
  ...ADJUSTED_CYCLE,
  items: [
    cycleItem({ name: 'Alcatra', opening_value: '4000.00', entries_value: '0.00', cost_adjustments_value: '-500.00', closing_value: '2800.00', cmv: '700.00', parts: { ...noParts, raw_counted: '700.00' } }),
    cycleItem({ item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d44', name: 'Queijo', opening_value: '60.00', entries_value: '0.00', cost_adjustments_value: '-10.00', closing_value: '50.00', cmv: '0.00', parts: noParts }),
  ],
}

// --- the sales of the cycle (Stock-Count 60 and 61) -----------------------------------------------------

/** A cycle with its revenue: the sales of 23 to 29/11, all with value. */
export const CYCLE_SALES: CycleSales = {
  start: '2026-11-23',
  end: '2026-11-29',
  reasons: [],
  unconfirmed_closings: [],
  missing_days: [],
  crossing_postings: [],
  overlaps: [],
  postings_without_value: [],
  postings_incomplete_value: [],
  covered_percent: '92.0',
}

/** The cycle of CT-0041 with the sales read: CMV 775,70 over 2.800,00. */
export const SOLD_CYCLE: Cycle = {
  ...CYCLE_CT0041,
  composition: { ...CYCLE_CT0041.composition, unexplained: '278.70', sales: '400.00' },
  revenue: '2800.00',
  cmv_percent: '27.70',
  sales: CYCLE_SALES,
}

/** The same cycle without CMV %: days of sales are missing. */
export const UNSOLD_CYCLE: Cycle = {
  ...CYCLE_CT0041,
  sales: { ...CYCLE_SALES, reasons: ['missing_days'], missing_days: [{ start: '2026-11-24', end: '2026-11-24' }], covered_percent: null },
}
