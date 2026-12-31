// Sales responses as the API answers them, for tests and stories. Names are fictitious.
import type {
  ClosedDay,
  ImportResult,
  ManualLine,
  MissingDays,
  Overlap,
  MissingValue,
  Paginated,
  PairingLink,
  PairingProduct,
  PostingDetail,
  PostingItem,
  PostingListEntry,
  PostingsSummary,
  Preview,
  PreviewItem,
  ProductOptions,
  SalesStatus,
  Suggestion,
  ValueQuestion,
} from './types'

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
    reversed_at: null,
    reversed_by_name: null,
    total_revenue: '18478.00',
    value_pending: false,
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
  }),
]

export function postingsPage(
  postings: PostingListEntry[],
  meta: Partial<Paginated<PostingListEntry>['meta']> = {},
): Paginated<PostingListEntry> {
  return { data: postings, meta: { page: 1, page_size: 20, total_items: postings.length, total_pages: 1, ...meta } }
}

export const SUMMARY: PostingsSummary = {
  consumption_value: '18432.50',
  postings: 6,
  total_revenue: '98210.00',
  covered_percent: '92.0',
  postings_without_value: 0,
  postings_value_pending: 0,
}

/** Two gaps, the newest first, as GET /sales/missing-days (Sales 40). */
export const MISSING_DAYS: MissingDays = {
  since: '2026-09-14',
  ranges: [
    { start: '2026-11-10', end: '2026-11-10', days: 1 },
    { start: '2026-10-27', end: '2026-10-29', days: 3 },
  ],
  total_days: 4,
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
      value_confirmed: false,
    },
    rows: [
      { line: 2, code: '001577', key: '1577', name: 'Pizza Margherita G', quantity: '42.000', unit_price: '69.90', total: '2935.80', revenue: '2935.80', unread_value: null },
      { line: 3, code: '000210', key: '210', name: 'Refrigerante lata', quantity: '120.000', unit_price: '6.50', total: '780.00', revenue: '780.00', unread_value: null },
      { line: 4, code: '000999', key: '999', name: '(Pizza grande)', quantity: '42.000', unit_price: '0.01', total: '0.42', revenue: '0.42', unread_value: null },
    ],
    skipped: [],
    total_units: '204.000',
    total_revenue: '3716.22',
    reversed_postings: [],
    value_question: null,
    ...overrides,
  }
}

/** The question of a "Valor" column without a total column (Sales 30), fictitious numbers. */
export const VALUE_QUESTION: ValueQuestion = {
  column: 'Valor',
  code: '774',
  name: 'PIZZA CALABRESA G',
  quantity: '42.000',
  value: '2058.00',
  example_as_unit: '86436.00',
  revenue_as_unit: '86436.00',
  revenue_as_total: '2058.00',
}

export const MISSING_VALUE: MissingValue = {
  count: 2,
  accepted: 0,
  products: [
    { code: '001548', name: 'NHOQUE RODIZIO', quantity: '4.000', unread: false },
    { code: '001549', name: 'FETTUCCINE RODIZIO', quantity: '6.000', unread: true },
  ],
}

/** A suggestion of a resale item, as the API of Sales 34 sends it. */
export const RESALE_SUGGESTION: Suggestion = {
  kind: 'resale_item',
  recipe: null,
  item: { id: '3b4c5d6e-7f80-4a9b-8c1d-2e3f4a5b6c09', name: 'Coca-Cola lata 350 ml', unit: 'un', is_active: true },
  similarity: '1.000',
  confidence: 'high',
  reason: 'SAME_NAME',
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

// --- pairing (Sales 12) ------------------------------------------------------------------------------

export const RECIPE_NHOQUE = { id: '2a3b4c5d-6e7f-4a8b-9c0d-1e2f3a4b5c63', code: 'REC-063', name: 'Nhoque ao Molho Bolonhesa', is_active: true }
export const RECIPE_CALABRESA = { id: '2a3b4c5d-6e7f-4a8b-9c0d-1e2f3a4b5c14', code: 'REC-014', name: 'Pizza de Calabresa G', is_active: true }
export const ITEM_CHOPP = { id: '3b4c5d6e-7f80-4a9b-8c1d-2e3f4a5b6c01', name: 'Chopp Brahma', unit: 'un' as const, is_active: true }

export function pairingProduct(overrides: Partial<PairingProduct> = {}): PairingProduct {
  return {
    code: '774',
    key: '774',
    name: 'CALABRESA G',
    quantity: '6.500',
    unit_price: '48.29',
    revenue: '313.89',
    no_value: false,
    status: 'pending',
    link: null,
    suggestion: null,
    inactive_recipe: null,
    ...overrides,
  }
}

export function linkOf(product: PairingProduct, target: Partial<PairingLink>): PairingLink {
  return {
    id: '4c5d6e7f-8091-4aab-9c2d-3e4f5a6b7c' + product.key.padStart(2, '0').slice(-2),
    code: product.code,
    key: product.key,
    name: product.name,
    target_kind: 'recipe',
    recipe: null,
    item: null,
    warning: null,
    ...target,
  }
}

const highRecipe = (recipe: typeof RECIPE_NHOQUE): Suggestion => ({
  kind: 'recipe',
  recipe,
  item: null,
  similarity: '0.920',
  confidence: 'high',
  reason: 'SIMILAR_NAME',
})

/** The rows of the frame 649:2, in the order of the backend: no value first, then by revenue. */
export function pairingProducts(): PairingProduct[] {
  const calabresa = pairingProduct({ status: 'suggested', suggestion: highRecipe(RECIPE_CALABRESA) })
  const linked = pairingProduct({ code: '1577', key: '1577', name: 'PIZZA MARGHERITA G', quantity: '42.000', unit_price: '69.90', revenue: '2935.80', status: 'linked' })
  const ignored = pairingProduct({ code: '001066', key: '1066', name: '(RISOTTO)', quantity: '1.000', unit_price: '0.00', revenue: '0.00', status: 'ignored' })
  ignored.link = linkOf(ignored, { target_kind: 'ignore' })
  return [
    pairingProduct({ code: '001548', key: '1548', name: 'NHOQUE AO MOLHO BOLONHESA RODIZIO', quantity: '4.000', unit_price: null, revenue: null, no_value: true, status: 'suggested', suggestion: highRecipe(RECIPE_NHOQUE) }),
    pairingProduct({ code: '001549', key: '1549', name: 'FETTUCCINE AO BECHAMEL E TIRAS DE FRANGO', quantity: '6.000', unit_price: null, revenue: null, no_value: true, status: 'suggested', suggestion: { ...highRecipe(RECIPE_NHOQUE), confidence: 'review', similarity: '0.610' } }),
    { ...linked, link: linkOf(linked, { recipe: { ...RECIPE_CALABRESA, code: 'REC-020', name: 'Pizza Margherita G' } }) },
    calabresa,
    pairingProduct({ code: '001038', key: '1038', name: 'CHOPP BRAHMA HAPPY HOUR', quantity: '29.000', unit_price: '8.69', revenue: '252.01' }),
    pairingProduct({ code: '2093', key: '2093', name: 'MORANGO', quantity: '5.000', unit_price: '0.01', revenue: '0.05', status: 'suggested', suggestion: { kind: 'ignore', recipe: null, item: null, similarity: null, confidence: 'high', reason: 'PLACEHOLDER_PRICE' } }),
    ignored,
  ]
}

export const PRODUCT_OPTIONS: ProductOptions = {
  recipes: [{ id: RECIPE_CALABRESA.id, code: 'REC-014', name: 'Pizza de Calabresa G', category: 'Pizzas' }],
  resale_items: [{ id: '3b4c5d6e-7f80-4a9b-8c1d-2e3f4a5b6c02', name: 'Água mineral 500 ml', sku: 'BEB-0201', category: 'Bebidas', unit: 'un', is_resale: true }],
  unmarked_items: [{ id: ITEM_CHOPP.id, name: 'Chopp Brahma', sku: null, category: 'Bebidas', unit: 'un', is_resale: false }],
}

// --- manual entry (Sales 13) -----------------------------------------------------------------------

/** The search "ca" of the frame 653:2. */
export const MANUAL_OPTIONS: ProductOptions = {
  recipes: [
    { id: '4c5d6e7f-8091-4a0b-9c2d-3e4f5a6b7c51', code: 'REC-051', name: 'Camarão à Moda da Casa (2 pessoas)', category: 'Frutos do mar' },
    { id: '4c5d6e7f-8091-4a0b-9c2d-3e4f5a6b7c38', code: 'REC-038', name: 'Carne de Sol G', category: 'Carnes' },
    { id: RECIPE_CALABRESA.id, code: 'REC-014', name: 'Pizza de Calabresa G', category: 'Pizzas' },
  ],
  resale_items: [
    { id: '5d6e7f80-91a2-4b1c-8d3e-4f5a6b7c8d01', name: 'Cachaça Ypióca 1 L', sku: null, category: 'Bebidas', unit: 'un', is_resale: true },
  ],
  unmarked_items: [
    { id: '5d6e7f80-91a2-4b1c-8d3e-4f5a6b7c8d02', name: 'Caldo de cana (garrafa 300 ml)', sku: null, category: 'Bebidas', unit: 'un', is_resale: false },
  ],
}

export function manualLine(overrides: Partial<ManualLine> = {}): ManualLine {
  const kind = overrides.kind ?? 'recipe'
  const id = overrides.id ?? RECIPE_CALABRESA.id
  return { key: `${kind}:${id}`, kind, id, name: 'Pizza de Calabresa G', subtitle: 'REC-014 · Pizzas', quantity: '6.500', ...overrides }
}

// --- review and result (Sales 14; Sales 21: expected consumption, nothing leaves the stock) ----------

const uuid = (tail: number) => `6e7f8091-a2b3-4c4d-8e5f-${String(tail).padStart(12, '0')}`

export function previewItem(overrides: Partial<PreviewItem> = {}): PreviewItem {
  return {
    item_id: uuid(1),
    name: 'Frango (peito)',
    category: 'Proteínas',
    unit: 'kg',
    kind: 'raw',
    requested: '8.700',
    total_value: '217.50',
    unit_cost: '25.0000',
    ...overrides,
  }
}

/** The six rows of the frame K02, then two more for the second page. */
export function previewItems(): PreviewItem[] {
  return [
    previewItem(),
    previewItem({ item_id: uuid(2), name: 'Molho da casa', category: 'Molhos', unit: 'l', kind: 'semi_prepared', requested: '1.200', total_value: '38.40', unit_cost: '32.0000' }),
    previewItem({ item_id: uuid(4), name: 'Camarão limpo', category: 'Frutos do mar', requested: '5.000', total_value: '410.00', unit_cost: '82.0000' }),
    previewItem({ item_id: uuid(5), name: 'Azeite de oliva', category: 'Mercearia', unit: 'l', requested: '2.600', total_value: '98.80', unit_cost: '38.0000' }),
    previewItem({ item_id: uuid(6), name: 'Queijo muçarela', category: 'Laticínios', requested: '5.600', total_value: '224.00', unit_cost: '40.0000' }),
    previewItem({ item_id: uuid(8), name: 'Chopp claro 350 ml', category: 'Bebidas', unit: 'un', requested: '19.000', total_value: '91.20', unit_cost: '4.8000' }),
    previewItem({ item_id: uuid(7), name: 'Farinha de trigo', category: 'Secos', requested: '11.300', total_value: '113.00', unit_cost: '10.0000' }),
    previewItem({ item_id: uuid(3), name: 'Molho de tomate rústico', category: 'Molhos', unit: 'l', kind: 'semi_prepared', requested: '0.800', total_value: '0.00', unit_cost: null }),
  ]
}

/** The resale item of the frame K02 (the pairing sent it to an item). */
export const RESALE_ITEM_ID = uuid(8)

export function preview(overrides: Partial<Preview> = {}): Preview {
  const items = previewItems()
  return {
    period: { start: '2026-11-08', end: '2026-11-17', days: 10 },
    overlaps: [],
    overlaps_total: 0,
    closed_days: [],
    reversed_postings: [],
    coverage: { revenue: { covered: '17000.00', total: '18478.00', percent: '92.0' }, units: { covered: '880.000', total: '1000.000', percent: '88.0' } },
    summary: { products: 169, posted_products: 150, ignored_products: 19, items: items.length, consumption_value: '18432.50' },
    warnings: [],
    items,
    missing_value: { count: 0, accepted: 0, products: [] },
    pending_products: 0,
    ...overrides,
  }
}

export function postingItem(overrides: Partial<PostingItem> = {}): PostingItem {
  return {
    item_id: uuid(1),
    name: 'Frango (peito)',
    category: 'Proteínas',
    kind: 'raw',
    is_resale: false,
    unit: 'kg',
    requested: '8.700',
    total_value: '217.50',
    ...overrides,
  }
}

/** The posting of the frame K03. */
export function postingDetail(overrides: Partial<PostingDetail> = {}): PostingDetail {
  const items = [
    postingItem(),
    postingItem({ item_id: uuid(2), name: 'Molho da casa', category: 'Molhos', kind: 'semi_prepared', unit: 'l', requested: '1.200', total_value: '38.40' }),
    postingItem({ item_id: uuid(4), name: 'Camarão limpo', category: 'Frutos do mar', requested: '5.000', total_value: '410.00' }),
    postingItem({ item_id: uuid(5), name: 'Azeite de oliva', category: 'Mercearia', unit: 'l', requested: '2.600', total_value: '98.80' }),
    postingItem({ item_id: uuid(6), name: 'Queijo muçarela', category: 'Laticínios', requested: '5.600', total_value: '224.00' }),
    postingItem({ item_id: uuid(8), name: 'Chopp claro 350 ml', category: 'Bebidas', is_resale: true, unit: 'un', requested: '19.000', total_value: '91.20' }),
    postingItem({ item_id: uuid(7), name: 'Farinha de trigo', category: 'Secos', requested: '11.300', total_value: '113.00' }),
  ]
  return {
    id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e07',
    code: 'VD-2026-007',
    status: 'confirmed',
    source: 'file',
    period_start: '2026-11-03',
    period_end: '2026-11-09',
    file: { name: 'curva_abc_de_vendas_09_11_2026.xlsx', size: 48211, sha256: 'a'.repeat(64), uploaded_at: '2026-11-10T09:10:00-03:00' },
    confirmed_at: '2026-11-10T09:12:00-03:00',
    created_by_name: 'Carlos André',
    coverage: { revenue: { covered: '17000.00', total: '18478.00', percent: '92.0' }, units: { covered: '880.000', total: '1000.000', percent: '88.0' } },
    consumption_value: '18432.50',
    items,
    products: [
      postingProduct({ position: 1 }),
      postingProduct({ position: 2, code: '2001', name: 'Chopp claro 350 ml', quantity: '19.000', target_kind: 'resale_item', recipe_code: null, recipe_name: null, item_id: uuid(8) }),
      postingProduct({ position: 3, code: '9001', name: 'Couvert', quantity: '40.000', target_kind: 'ignore', recipe_code: null, recipe_name: null }),
    ],
    reversal: null,
    pending_overlaps: [],
    pending_overlaps_total: 0,
    missing_value_products: 0,
    value_pending: false,
    value_confirmed_at: null,
    value_confirmed_by_name: null,
    ...overrides,
  }
}

export function postingProduct(overrides: Partial<PostingDetail['products'][number]> = {}): PostingDetail['products'][number] {
  return {
    position: 1,
    code: '1001',
    name: 'Pizza de Calabresa G',
    quantity: '12.000',
    unit_price: '59.90',
    revenue: '718.80',
    target_kind: 'recipe',
    recipe_code: 'REC-014',
    recipe_name: 'Pizza de Calabresa G',
    item_id: null,
    ...overrides,
  }
}

// --- days without sales (Sales 29) -----------------------------------------------------------------

export function closedDay(overrides: Partial<ClosedDay> = {}): ClosedDay {
  return { day: '2026-11-10', created_at: '2026-11-11T09:00:00-03:00', created_by_name: 'Rafael Souza', ...overrides }
}
