import type { z } from 'zod'

import type {
  postingListSchema,
  postingsSummarySchema,
  rhythmSchema,
  salesStatusSchema,
  settingsSchema,
} from './schemas/posting.schema'
import type {
  importColumnsSchema,
  importedFileSchema,
  importedRowSchema,
  importResultSchema,
  overlapSchema,
  postingNoticeSchema,
  skippedRowSchema,
} from './schemas/import.schema'
import type {
  coverageSchema,
  linkSchema,
  linkTargetKindSchema,
  pairingCountsSchema,
  itemOptionSchema,
  pairingProductSchema,
  productOptionsSchema,
  recipeOptionSchema,
  resolveSchema,
  suggestionSchema,
} from './schemas/pairing.schema'
import type {
  postingDetailSchema,
  postingItemSchema,
  postingSchema,
  previewItemSchema,
  previewLotSchema,
  previewSchema,
  stockLevelSchema,
  unitSchema,
} from './schemas/review.schema'
import type { resolutionSchema, shortfallSchema, shortfallsSummarySchema } from './schemas/shortfall.schema'

export type Rhythm = z.infer<typeof rhythmSchema>
export type PostingListEntry = z.infer<typeof postingListSchema>
export type PostingStatus = PostingListEntry['status']
export type PostingSource = PostingListEntry['source']
export type PostingsSummary = z.infer<typeof postingsSummarySchema>
export type SalesStatus = z.infer<typeof salesStatusSchema>
export type SalesSettings = z.infer<typeof settingsSchema>

/** "periodo" of the URL: this month, the last 30 or 90 days (Sales 10 §8). */
export type PeriodPreset = 'mes' | '30-dias' | '90-dias'

/** Filters of the history as kept in the URL. */
export interface PostingsFilters {
  search: string
  status: PostingStatus | null
  source: PostingSource | null
  period: PeriodPreset | null
  page: number
}

/** What the list asks the API: the period already as the first instant (ISO 8601). */
export interface PostingsQuery {
  search: string
  status: PostingStatus | null
  source: PostingSource | null
  confirmedFrom: string | null
  page: number
}

export interface PaginationMeta {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface Paginated<T> {
  data: T[]
  meta: PaginationMeta
}

// --- new posting: upload and period (Sales 11) -------------------------------------------------

export type ImportResult = z.infer<typeof importResultSchema>
export type ImportedFile = z.infer<typeof importedFileSchema>
export type ImportColumns = z.infer<typeof importColumnsSchema>
export type ImportedRow = z.infer<typeof importedRowSchema>
export type SkippedRow = z.infer<typeof skippedRowSchema>
export type PostingNotice = z.infer<typeof postingNoticeSchema>
export type Overlap = z.infer<typeof overlapSchema>

/** The five form fields of POST /sales/imports: '' turns an optional column off ("Nenhuma"). */
export interface ColumnMapping {
  code_column: string
  name_column: string
  quantity_column: string
  price_column: string
  total_column: string
}

/** The days the sales cover, "YYYY-MM-DD", both counted. */
export interface PostingPeriod {
  start: string
  end: string
}

// --- pairing (Sales 12) ------------------------------------------------------------------------------

export type LinkTargetKind = z.infer<typeof linkTargetKindSchema>
export type PairingLink = z.infer<typeof linkSchema>
export type Suggestion = z.infer<typeof suggestionSchema>
export type PairingProduct = z.infer<typeof pairingProductSchema>
export type Coverage = z.infer<typeof coverageSchema>
export type PairingCounts = z.infer<typeof pairingCountsSchema>
export type ResolveResult = z.infer<typeof resolveSchema>
export type ProductOptions = z.infer<typeof productOptionsSchema>
export type RecipeOption = z.infer<typeof recipeOptionSchema>
export type ItemOption = z.infer<typeof itemOptionSchema>
export type PairingTab = 'pending' | 'paired' | 'ignored'

/** A row of the upload as POST /links/resolve takes it. */
export interface ProductRowInput {
  code: string
  name: string
  quantity: string
  unit_price: string | null
  revenue: string | null
}

/** Body of POST /links: only the id of the kind chosen (Sales 03 §5). */
export type LinkInput = { code: string; name: string } & (
  | { target_kind: 'recipe'; recipe_id: string }
  | { target_kind: 'resale_item'; item_id: string; mark_as_resale?: boolean }
  | { target_kind: 'ignore' }
)

// --- manual entry (Sales 13) -----------------------------------------------------------------------

/** `?modo=` of the new posting: the import or the manual entry (D1). */
export type PostingMode = 'arquivo' | 'manual'
export type ManualKind = 'recipe' | 'resale_item'

/** A dish or resale item added by hand (§7). The quantity is the fixed-point text of the field. */
export interface ManualLine {
  /** `${kind}:${id}`: one line per destination. */
  key: string
  kind: ManualKind
  id: string
  name: string
  subtitle: string
  quantity: string | null
}

/** An option of the manual search; `markable` ones are marked as resale before they are added. */
export interface ProductOption {
  group: ManualKind | 'unmarked'
  id: string
  name: string
  subtitle: string
  markable: boolean
}

/** A line of the manual PostingRequest (Sales 05 §5). */
export type ManualLineInput =
  | { target_kind: 'recipe'; recipe_id: string; quantity: string }
  | { target_kind: 'resale_item'; item_id: string; quantity: string }

// --- review and result (Sales 14) --------------------------------------------------------------------

export type Preview = z.infer<typeof previewSchema>
export type PreviewItem = z.infer<typeof previewItemSchema>
export type PreviewLot = z.infer<typeof previewLotSchema>
export type PreviewWarning = Preview['warnings'][number]
export type ReviewSummary = Preview['summary']
export type Posting = z.infer<typeof postingSchema>
export type PostingDetail = z.infer<typeof postingDetailSchema>
export type PostingItem = z.infer<typeof postingItemSchema>
export type StockUnit = z.infer<typeof unitSchema>
export type StockLevel = z.infer<typeof stockLevelSchema>
/** Computed from the item (§9.1). */
export type ItemSituation = 'posted' | 'shortfall' | 'below_minimum' | 'only_expired'

/** The body of POST /postings/preview and POST /postings (Sales 05 §5). */
export type PostingRequest = { period_start: string; period_end: string } & (
  | {
      source: 'file'
      file: { name: string; size: number; sha256: string; uploaded_at: string }
      rows: ProductRowInput[]
    }
  | { source: 'manual'; lines: ManualLineInput[] }
)

// --- shortfalls and reversal (Sales 15) ---------------------------------------------------------------

export type Shortfall = z.infer<typeof shortfallSchema>
export type ShortfallPosting = Shortfall['postings'][number]
export type ShortfallsSummary = z.infer<typeof shortfallsSummarySchema>
export type Resolution = z.infer<typeof resolutionSchema>
export type ShortfallReason = Shortfall['reason']
/** The reasons the list filters by (MIXED is only an answer). */
export type ShortfallReasonFilter = 'NO_STOCK' | 'ONLY_EXPIRED'

export interface ShortfallsFilters {
  search: string
  reason: ShortfallReasonFilter | null
  page: number
}

/** One posting in "O que será baixado" (§9.1). */
export interface ShortfallShare {
  posting: ShortfallPosting
  writeOff: string
  remains: string
}
