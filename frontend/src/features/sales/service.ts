import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { IMPORT_TIMEOUT_MS, POSTINGS_PAGE_SIZE } from './constants'
import { importResultSchema, periodCheckSchema } from './schemas/import.schema'
import { postingListSchema, postingsSummarySchema, salesStatusSchema, settingsSchema } from './schemas/posting.schema'
import type {
  ColumnMapping,
  ImportResult,
  Overlap,
  Paginated,
  PostingListEntry,
  PostingPeriod,
  PostingsQuery,
  PostingsSummary,
  Rhythm,
  SalesSettings,
  SalesStatus,
} from './types'

const listEnvelope = paginatedEnvelope(postingListSchema)
const summaryEnvelope = successEnvelope(postingsSummarySchema)
const statusEnvelope = successEnvelope(salesStatusSchema)
const settingsEnvelope = successEnvelope(settingsSchema)
const importEnvelope = successEnvelope(importResultSchema)
const periodCheckEnvelope = successEnvelope(periodCheckSchema)

/** Parameters of GET /sales/postings (Sales 08 §5): only the filters in use. */
export function toListParams(query: PostingsQuery): Record<string, string | number> {
  const params: Record<string, string | number> = {}
  if (query.status) params.status = query.status
  if (query.source) params.source = query.source
  const search = query.search.trim()
  if (search) params.search = search
  if (query.confirmedFrom) params.confirmed_from = query.confirmedFrom
  params.page = query.page
  params.page_size = POSTINGS_PAGE_SIZE
  return params
}

/** One function per endpoint of /sales; each answer is checked against its schema. */
export const salesService = {
  async listPostings(query: PostingsQuery): Promise<Paginated<PostingListEntry>> {
    const { data } = await http.get<unknown>('/sales/postings', { params: toListParams(query) })
    const parsed = listEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** The cards; the consumption follows the period of the filter, the others do not. */
  async getPostingsSummary(confirmedFrom: string | null): Promise<PostingsSummary> {
    const params = confirmedFrom ? { confirmed_from: confirmedFrom } : {}
    const { data } = await http.get<unknown>('/sales/postings/summary', { params })
    return summaryEnvelope.parse(data).data
  },

  async getStatus(): Promise<SalesStatus> {
    const { data } = await http.get<unknown>('/sales/status')
    return statusEnvelope.parse(data).data
  },

  async getSettings(): Promise<SalesSettings> {
    const { data } = await http.get<unknown>('/sales/settings')
    return settingsEnvelope.parse(data).data
  },

  /** The cash register report (multipart, ADR-002); a mapping reads it again with other columns. */
  async importFile(file: File, mapping?: ColumnMapping): Promise<ImportResult> {
    const body = new FormData()
    body.append('file', file)
    for (const [key, value] of Object.entries(mapping ?? {})) body.append(key, value)
    // The default header is JSON: without this the body would not be multipart (D1, api-contract §7.1)
    const { data } = await http.post<unknown>('/sales/imports', body, {
      headers: { 'Content-Type': undefined },
      timeout: IMPORT_TIMEOUT_MS,
    })
    return importEnvelope.parse(data).data
  },

  /** The confirmed postings that share days with the period (Sales 04, revision 2). */
  async checkPeriod(period: PostingPeriod): Promise<Overlap[]> {
    const { data } = await http.get<unknown>('/sales/periods/check', {
      params: { period_start: period.start, period_end: period.end },
    })
    return periodCheckEnvelope.parse(data).data.overlaps
  },

  async updateSettings(rhythm: Rhythm): Promise<SalesSettings> {
    const { data } = await http.patch<unknown>('/sales/settings', { rhythm })
    return settingsEnvelope.parse(data).data
  },
}
