// Sales responses as the API answers them, for tests and stories. Names are fictitious.
import type {
  ImportResult,
  ManualLine,
  Overlap,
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
  Shortfall,
  ShortfallPosting,
  ShortfallsSummary,
  Suggestion,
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
    pairingProduct({ code: '2093', key: '2093', name: 'MORANGO', quantity: '5.000', unit_price: '0.01', revenue: '0.05', status: 'suggested', suggestion: { kind: 'ignore', recipe: null, similarity: null, confidence: 'high', reason: 'PLACEHOLDER_PRICE' } }),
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

// --- review and result (Sales 14) --------------------------------------------------------------------

const uuid = (tail: number) => `6e7f8091-a2b3-4c4d-8e5f-${String(tail).padStart(12, '0')}`

export function previewItem(overrides: Partial<PreviewItem> = {}): PreviewItem {
  return {
    item_id: uuid(1),
    name: 'Frango (peito)',
    category: 'Proteínas',
    unit: 'kg',
    kind: 'raw',
    min_stock: '5.000',
    requested: '8.700',
    posted: '6.400',
    shortfall: '2.300',
    reason: 'NO_STOCK',
    total_value: '217.50',
    unit_cost: '33.9844',
    balance_after: '0.000',
    level_after: 'out_of_stock',
    below_minimum_after: true,
    lots: [],
    ...overrides,
  }
}

/** The six rows of the frame 653:327, then two plain ones. */
export function previewItems(): PreviewItem[] {
  return [
    previewItem(),
    previewItem({
      item_id: uuid(2),
      name: 'Molho da casa',
      category: 'Molhos',
      unit: 'l',
      kind: 'semi_prepared',
      min_stock: '2.000',
      requested: '1.200',
      posted: '1.200',
      shortfall: '0.000',
      reason: null,
      total_value: '38.40',
      balance_after: '1.800',
      level_after: 'low',
      lots: [{ lot_id: uuid(90), code: 'OP-2026-084', expires_at: '2099-11-20T12:00:00-03:00', quantity: '1.200' }],
    }),
    previewItem({
      item_id: uuid(3),
      name: 'Molho de tomate rústico',
      category: 'Molhos',
      unit: 'l',
      kind: 'semi_prepared',
      min_stock: '1.000',
      requested: '0.800',
      posted: '0.000',
      shortfall: '0.800',
      reason: 'ONLY_EXPIRED',
      total_value: '0.00',
      balance_after: '2.000',
      level_after: 'ideal',
      below_minimum_after: false,
      lots: [{ lot_id: uuid(91), code: 'OP-2026-071', expires_at: '2026-11-01T12:00:00-03:00', quantity: '0.000' }],
    }),
    previewItem({ item_id: uuid(4), name: 'Camarão limpo', category: 'Frutos do mar', requested: '5.800', posted: '5.000', shortfall: '0.800', total_value: '410.00' }),
    previewItem({
      item_id: uuid(5),
      name: 'Azeite de oliva',
      category: 'Mercearia',
      unit: 'l',
      min_stock: '3.000',
      requested: '2.600',
      posted: '2.600',
      shortfall: '0.000',
      reason: null,
      total_value: '98.80',
      balance_after: '1.400',
      level_after: 'critical',
    }),
    previewItem({
      item_id: uuid(6),
      name: 'Queijo muçarela',
      category: 'Laticínios',
      min_stock: '10.000',
      requested: '5.600',
      posted: '5.600',
      shortfall: '0.000',
      reason: null,
      total_value: '224.00',
      balance_after: '8.600',
      level_after: 'low',
    }),
    previewItem({
      item_id: uuid(7),
      name: 'Farinha de trigo',
      category: 'Secos',
      requested: '11.300',
      posted: '11.300',
      shortfall: '0.000',
      reason: null,
      total_value: '113.00',
      balance_after: '28.700',
      level_after: 'ideal',
      below_minimum_after: false,
    }),
    previewItem({
      item_id: uuid(8),
      name: 'Chopp Brahma 350 ml',
      category: 'Bebidas',
      unit: 'un',
      requested: '19.000',
      posted: '19.000',
      shortfall: '0.000',
      reason: null,
      total_value: '91.20',
      balance_after: '101.000',
      level_after: 'ideal',
      below_minimum_after: false,
    }),
  ]
}

export function preview(overrides: Partial<Preview> = {}): Preview {
  const items = previewItems()
  return {
    period: { start: '2026-11-08', end: '2026-11-17', days: 10 },
    overlaps: [],
    reversed_postings: [],
    coverage: { revenue: { covered: '17000.00', total: '18478.00', percent: '92.0' }, units: { covered: '880.000', total: '1000.000', percent: '88.0' } },
    summary: {
      products: 169,
      posted_products: 150,
      ignored_products: 19,
      items: items.length,
      consumption_value: '18432.50',
      items_with_shortfall: 3,
      items_below_minimum: 5,
    },
    warnings: [],
    items,
    ...overrides,
  }
}

export function postingItem(overrides: Partial<PostingItem> = {}): PostingItem {
  return {
    item_id: uuid(7),
    name: 'Farinha de trigo',
    category: 'Secos',
    kind: 'raw',
    is_resale: false,
    unit: 'kg',
    requested: '11.300',
    posted: '11.300',
    shortfall: '0.000',
    resolved: '0.000',
    min_stock: '5.000',
    balance_after: '28.700',
    reason: null,
    total_value: '113.00',
    balance_now: '28.700',
    level_now: 'ideal',
    below_minimum: false,
    ...overrides,
  }
}

/** The posting of the frame 654:2. */
export function postingDetail(overrides: Partial<PostingDetail> = {}): PostingDetail {
  const items = [
    postingItem(),
    postingItem({ item_id: uuid(6), name: 'Queijo muçarela', category: 'Laticínios', requested: '5.600', posted: '5.600', total_value: '224.00', min_stock: '10.000', balance_after: '8.600', balance_now: '8.600', level_now: 'low', below_minimum: true }),
    postingItem({ item_id: uuid(1), name: 'Frango (peito)', category: 'Proteínas', requested: '8.700', posted: '6.400', shortfall: '2.300', reason: 'NO_STOCK', total_value: '217.50', balance_after: '0.000', balance_now: '0.000', level_now: 'out_of_stock', below_minimum: true }),
    postingItem({ item_id: uuid(4), name: 'Camarão limpo', category: 'Frutos do mar', requested: '5.800', posted: '5.000', shortfall: '0.800', reason: 'NO_STOCK', total_value: '410.00', min_stock: '2.000', balance_after: '0.000', balance_now: '0.000', level_now: 'out_of_stock', below_minimum: true }),
    postingItem({ item_id: uuid(2), name: 'Molho da casa', category: 'Molhos', kind: 'semi_prepared', unit: 'l', requested: '1.200', posted: '1.200', total_value: '38.40', min_stock: '2.000', balance_after: '1.800', balance_now: '1.800', level_now: 'low', below_minimum: true }),
    postingItem({ item_id: uuid(8), name: 'Chopp Brahma 350 ml', category: 'Bebidas', is_resale: true, unit: 'un', requested: '19.000', posted: '19.000', total_value: '91.20', balance_after: '101.000', balance_now: '101.000' }),
    postingItem({ item_id: uuid(5), name: 'Azeite de oliva', category: 'Mercearia', unit: 'l', requested: '2.600', posted: '2.600', total_value: '98.80', min_stock: '3.000', balance_after: '1.400', balance_now: '1.400', level_now: 'critical', below_minimum: true }),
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
    products: [],
    below_minimum: [uuid(2), uuid(5), uuid(6), uuid(1), uuid(4)],
    shortfalls_pending: 3,
    reversal: null,
    resolutions: [],
    ...overrides,
  }
}

// --- shortfalls (Sales 15) ---------------------------------------------------------------------------

export function shortfallPosting(overrides: Partial<ShortfallPosting> = {}): ShortfallPosting {
  return {
    posting_id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e07',
    code: 'VD-2026-007',
    period_start: '2026-11-03',
    period_end: '2026-11-09',
    confirmed_at: '2026-11-10T09:12:00-03:00',
    pending: '2.300',
    reason: 'NO_STOCK',
    ...overrides,
  }
}

export function shortfall(overrides: Partial<Shortfall> = {}): Shortfall {
  return {
    item_id: uuid(1),
    name: 'Frango (peito)',
    unit: 'kg',
    pending: '2.300',
    reason: 'NO_STOCK',
    balance: '10.000',
    coverable: '2.300',
    coverable_value: '71.76',
    average_cost: '31.2000',
    postings: [shortfallPosting()],
    ...overrides,
  }
}

/** The four rows of the frame 659:2. */
export function shortfalls(): Shortfall[] {
  const older = shortfallPosting({ posting_id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e04', code: 'VD-2026-004', period_start: '2026-10-27', period_end: '2026-11-02', confirmed_at: '2026-11-03T09:00:00-03:00', pending: '1.500' })
  return [
    shortfall(),
    shortfall({ item_id: uuid(7), name: 'Farinha de trigo', pending: '3.500', balance: '40.000', coverable: '3.500', coverable_value: '35.00', average_cost: '10.0000', postings: [older, shortfallPosting({ pending: '2.000' })] }),
    shortfall({ item_id: uuid(4), name: 'Camarão limpo', pending: '0.800', balance: '0.000', coverable: '0.000', coverable_value: '0.00', postings: [shortfallPosting({ pending: '0.800' })] }),
    shortfall({
      item_id: uuid(3),
      name: 'Molho de tomate rústico',
      unit: 'l',
      pending: '2.000',
      reason: 'ONLY_EXPIRED',
      balance: '2.000',
      coverable: '0.000',
      coverable_value: '0.00',
      postings: [shortfallPosting({ pending: '2.000', reason: 'ONLY_EXPIRED' })],
    }),
  ]
}

export const SHORTFALLS_SUMMARY: ShortfallsSummary = {
  items: 4,
  postings: 2,
  posting_codes: ['VD-2026-004', 'VD-2026-007'],
  oldest_posting_code: 'VD-2026-004',
  oldest_confirmed_at: '2026-11-03T09:00:00-03:00',
  resolvable_items: 2,
}
