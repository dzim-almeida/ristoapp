import type { z } from 'zod'

import type {
  postingListSchema,
  missingDaysSchema,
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
  valueQuestionSchema,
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
  previewSchema,
  missingValueSchema,
  unitSchema,
} from './schemas/review.schema'
import type { closedDaySchema } from './schemas/closed-days.schema'

export type ClosedDay = z.infer<typeof closedDaySchema>
export type Rhythm = z.infer<typeof rhythmSchema>
export type PostingListEntry = z.infer<typeof postingListSchema>
export type PostingStatus = PostingListEntry['status']
export type PostingSource = PostingListEntry['source']
export type PostingsSummary = z.infer<typeof postingsSummarySchema>
export type MissingDays = z.infer<typeof missingDaysSchema>
export type MissingRange = MissingDays['ranges'][number]
export type SalesStatus = z.infer<typeof salesStatusSchema>
export type SalesSettings = z.infer<typeof settingsSchema>

/** "periodo" of the URL: the sales days of this month, the last one, or the last 30 or 90 days. */
export type PeriodPreset = 'mes' | 'mes-passado' | '30-dias' | '90-dias'

/** The sales days a preset covers, both ends included; null = no limit (Sales 41 §7). */
export interface SalesRange {
  from: string | null
  to: string | null
}

/** Filters of the history as kept in the URL. */
export interface PostingsFilters {
  search: string
  status: PostingStatus | null
  source: PostingSource | null
  period: PeriodPreset | null
  page: number
}

/** What the list asks the API. */
export interface PostingsQuery {
  search: string
  status: PostingStatus | null
  source: PostingSource | null
  /** Sales days, both ends included (Sales 39). */
  salesFrom: string | null
  salesTo: string | null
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
export type ValueQuestion = z.infer<typeof valueQuestionSchema>
export type PostingNotice = z.infer<typeof postingNoticeSchema>
export type Overlap = z.infer<typeof overlapSchema>

/** The five form fields of POST /sales/imports: '' turns an optional column off ("Nenhuma"). */
export interface ColumnMapping {
  code_column: string
  name_column: string
  quantity_column: string
  price_column: string
  total_column: string
  /** Sent only when the admin decided what the value columns are (Sales 30). */
  value_confirmed?: 'true'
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
/** The situation filter of the products; 'pending' covers the suggested ones (Sales 36 §8.1). */
export type PairingStatusFilter = 'pending' | 'linked' | 'ignored'

/** What the page says once posted (Sales 38): the saved figures and what the last review left open. */
export interface LaunchResult {
  posting: Posting
  /** Products without value the admin did not confirm; 0 when nothing waits. */
  missingValue: number
  /** Repeated periods not declared as other sales. */
  overlaps: Overlap[]
  /** Overlapping postings beyond the ones the review listed. */
  hiddenOverlaps: number
  costless: { id: string; name: string }[]
  skipped: SkippedRow[]
}

/** A line of the expected consumption, from the review or from the stored posting (Sales 36 §7). */
export interface ConsumptionRow {
  id: string
  name: string
  category: string
  kind: 'raw' | 'semi_prepared'
  isResale: boolean
  unit: StockUnit
  quantity: string
  value: string
  /** undefined: the posting does not keep it, so there is no column. null: no cost. */
  unitCost?: string | null
}

/** A row of the upload as POST /links/resolve takes it. */
export interface ProductRowInput {
  code: string
  name: string
  quantity: string
  unit_price: string | null
  revenue: string | null
  /** Only when true: an API before Sales 31 refuses an unknown field. */
  value_unread?: true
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
export type PreviewWarning = Preview['warnings'][number]
export type ReviewSummary = Preview['summary']
export type MissingValue = z.infer<typeof missingValueSchema>
export type Posting = z.infer<typeof postingSchema>
export type PostingDetail = z.infer<typeof postingDetailSchema>
export type PostingProduct = PostingDetail['products'][number]
export type PostingItem = z.infer<typeof postingItemSchema>
export type StockUnit = z.infer<typeof unitSchema>
/** The kind of item the review filters by (Sales 21 K02). */
export type ItemKindFilter = 'raw' | 'semi_prepared' | 'resale'

/** The body of POST /postings/preview and POST /postings (Sales 05 §5). `overlap_confirmations` goes only at
 * the confirmation, with the postings of the review the admin declared to be other sales (Sales 27). */
export type PostingRequest = {
  period_start: string
  period_end: string
  overlap_confirmations?: string[]
  /** The revenue is right without the products that have no value; only when true (Sales 31). */
  value_confirmed?: true
} & (
  | {
      source: 'file'
      file: { name: string; size: number; sha256: string; uploaded_at: string }
      rows: ProductRowInput[]
    }
  /** `revenue`: the total sold in the period, when the admin informs it (Sales 25). */
  | { source: 'manual'; lines: ManualLineInput[]; revenue?: string }
)
