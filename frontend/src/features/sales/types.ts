import type { z } from 'zod'

import type {
  postingListSchema,
  postingsSummarySchema,
  rhythmSchema,
  salesStatusSchema,
  settingsSchema,
} from './schemas/posting.schema'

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
