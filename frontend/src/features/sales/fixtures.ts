// Sales responses as the API answers them, for tests and stories. Names are fictitious.
import type { ImportResult, Overlap, Paginated, PostingListEntry, PostingsSummary, SalesStatus } from './types'

export function posting(overrides: Partial<PostingListEntry> = {}): PostingListEntry {
  return {
    id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e07',
    code: 'VD-2026-007',
    status: 'confirmed',
    source: 'file',
    file_format: 'xlsx',
    products_count: 169,
    period_start: '2026-11-03',
    period_end: '2026-11-09',
    confirmed_at: '2026-11-10T12:12:00Z',
    created_by_name: 'Carlos André',
    revenue_percent: '92.0',
    units_percent: '88.4',
    items_count: 48,
    items_with_shortfall: 3,
    reversed_at: null,
    reversed_by_name: null,
    ...overrides,
  }
}

/** The five lines of the frame 640:2. */
export const POSTINGS: PostingListEntry[] = [
  posting(),
  posting({
    id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e06',
    code: 'VD-2026-006',
    file_format: 'csv',
    products_count: 171,
    period_start: '2026-10-27',
    period_end: '2026-11-02',
    confirmed_at: '2026-11-03T11:55:00Z',
    revenue_percent: '94.2',
    units_percent: '91.0',
    items_count: 51,
    items_with_shortfall: 0,
  }),
  posting({
    id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e05',
    code: 'VD-2026-005',
    status: 'reversed',
    source: 'manual',
    file_format: null,
    products_count: 12,
    period_start: '2026-10-20',
    period_end: '2026-10-26',
    confirmed_at: '2026-10-27T13:30:00Z',
    created_by_name: 'Marcos Silva',
    revenue_percent: '100.0',
    units_percent: '100.0',
    items_count: 12,
    items_with_shortfall: 0,
    reversed_at: '2026-10-27T13:41:00Z',
    reversed_by_name: 'Marcos Silva',
  }),
  posting({
    id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e04',
    code: 'VD-2026-004',
    file_format: 'csv',
    products_count: 168,
    period_start: '2026-10-20',
    period_end: '2026-10-26',
    confirmed_at: '2026-10-27T13:41:00Z',
    revenue_percent: '91.0',
    units_percent: '89.0',
    items_count: 47,
    items_with_shortfall: 2,
  }),
  posting({
    id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e03',
    code: 'VD-2026-003',
    products_count: 166,
    period_start: '2026-10-13',
    period_end: '2026-10-19',
    confirmed_at: '2026-10-20T12:03:00Z',
    created_by_name: 'Marcos Silva',
    revenue_percent: '93.0',
    units_percent: '90.0',
    items_count: 49,
    items_with_shortfall: 0,
  }),
]

export function postingsPage(
  postings: PostingListEntry[],
  meta: Partial<Paginated<PostingListEntry>['meta']> = {},
): Paginated<PostingListEntry> {
  return { data: postings, meta: { page: 1, page_size: 20, total_items: postings.length, total_pages: 1, ...meta } }
}

export const SUMMARY: PostingsSummary = {
  month_postings: 6,
  last_period_start: '2026-11-03',
  last_period_end: '2026-11-09',
  consumption_value: '18432.50',
  last_revenue_percent: '92.0',
  open_shortfall_items: 7,
  open_shortfall_postings: 3,
}

export function salesStatus(overrides: Partial<SalesStatus> = {}): SalesStatus {
  return {
    posted_until: '2026-11-09',
    last_confirmed_at: '2026-11-10T12:12:00Z',
    rhythm: 'weekly',
    today: '2026-11-18',
    days_behind: 9,
    overdue: false,
    ...overrides,
  }
}

/** Nine days behind on a weekly rhythm is not yet overdue (strict, Sales 09 D2): ten is. */
export const OVERDUE_STATUS = salesStatus({ today: '2026-11-19', days_behind: 10, overdue: true })
export const NEVER_POSTED_STATUS = salesStatus({ posted_until: null, last_confirmed_at: null, days_behind: null, overdue: false })

// --- upload (Sales 11) ----------------------------------------------------------------------------

/** The answer of POST /sales/imports for the sample file, cut to three rows. */
export function importResult(overrides: Partial<ImportResult> = {}): ImportResult {
  return {
    file: {
      name: 'curva_abc_de_vendas_17_11_2026.csv',
      size: 14336,
      sha256: 'a'.repeat(64),
      uploaded_at: '2026-11-18T12:00:00Z',
      format: 'csv',
    },
    columns: {
      headers: ['codigo', 'nome', 'quantidade', 'valor', 'total'],
      code: 'codigo',
      name: 'nome',
      quantity: 'quantidade',
      price: 'valor',
      total: 'total',
      source: 'detected',
    },
    rows: [
      { line: 2, code: '001577', key: '1577', name: 'Pizza Margherita G', quantity: '42.000', unit_price: '69.90', total: '2935.80', revenue: '2935.80' },
      { line: 3, code: '000210', key: '210', name: 'Refrigerante lata', quantity: '120.000', unit_price: '6.50', total: '780.00', revenue: '780.00' },
      { line: 4, code: '000999', key: '999', name: '(Pizza grande)', quantity: '42.000', unit_price: '0.01', total: '0.42', revenue: '0.42' },
    ],
    skipped: [],
    total_units: '204.000',
    total_revenue: '3716.22',
    reversed_postings: [],
    ...overrides,
  }
}

/** The posting VD-2026-007 of the frame 644:2, overlapping 08/11 to 17/11. */
export const OVERLAP: Overlap = {
  posting_id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e07',
  code: 'VD-2026-007',
  period_start: '2026-11-03',
  period_end: '2026-11-09',
  confirmed_at: '2026-11-10T12:12:00Z',
  created_by_name: 'Carlos André',
}
