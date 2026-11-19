import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { POSTINGS_PAGE_SIZE } from './constants'
import { postingListSchema, postingsSummarySchema, salesStatusSchema, settingsSchema } from './schemas/posting.schema'
import type { Paginated, PostingListEntry, PostingsQuery, PostingsSummary, Rhythm, SalesSettings, SalesStatus } from './types'

const listEnvelope = paginatedEnvelope(postingListSchema)
const summaryEnvelope = successEnvelope(postingsSummarySchema)
const statusEnvelope = successEnvelope(salesStatusSchema)
const settingsEnvelope = successEnvelope(settingsSchema)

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

  async updateSettings(rhythm: Rhythm): Promise<SalesSettings> {
    const { data } = await http.patch<unknown>('/sales/settings', { rhythm })
    return settingsEnvelope.parse(data).data
  },
}
