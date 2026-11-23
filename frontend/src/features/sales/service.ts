import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { IMPORT_TIMEOUT_MS, POSTINGS_PAGE_SIZE, SHORTFALLS_PAGE_SIZE } from './constants'
import { importResultSchema, periodCheckSchema } from './schemas/import.schema'
import { acceptedSchema, itemOptionSchema, linkSchema, productOptionsSchema, resolveSchema } from './schemas/pairing.schema'
import { postingListSchema, postingsSummarySchema, salesStatusSchema, settingsSchema } from './schemas/posting.schema'
import { postingDetailSchema, postingSchema, previewSchema } from './schemas/review.schema'
import type { ReversalPayload } from './schemas/reversal.schema'
import { resolutionSchema, shortfallSchema, shortfallsSummarySchema } from './schemas/shortfall.schema'
import type {
  ItemOption,
  Resolution,
  Shortfall,
  ShortfallsFilters,
  ShortfallsSummary,
  Posting,
  PostingDetail,
  PostingRequest,
  Preview,
  ColumnMapping,
  ImportResult,
  LinkInput,
  Overlap,
  PairingLink,
  ProductOptions,
  ProductRowInput,
  ResolveResult,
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
const resolveEnvelope = successEnvelope(resolveSchema)
const linkEnvelope = successEnvelope(linkSchema)
const acceptedEnvelope = successEnvelope(acceptedSchema)
const optionsEnvelope = successEnvelope(productOptionsSchema)
const itemOptionEnvelope = successEnvelope(itemOptionSchema)
const previewEnvelope = successEnvelope(previewSchema)
const postingEnvelope = successEnvelope(postingSchema)
const postingDetailEnvelope = successEnvelope(postingDetailSchema)
const shortfallsEnvelope = paginatedEnvelope(shortfallSchema)
const shortfallsSummaryEnvelope = successEnvelope(shortfallsSummarySchema)
const resolutionEnvelope = successEnvelope(resolutionSchema)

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

  // --- pairing (Sales 12) -------------------------------------------------------------------------

  /** Links, suggestions, counts and coverage of the uploaded rows (Sales 03). */
  async resolveProducts(rows: ProductRowInput[]): Promise<ResolveResult> {
    const { data } = await http.post<unknown>('/sales/links/resolve', { rows })
    return resolveEnvelope.parse(data).data
  },

  async saveLink(link: LinkInput): Promise<PairingLink> {
    const { data } = await http.post<unknown>('/sales/links', link)
    return linkEnvelope.parse(data).data
  },

  async deleteLink(linkId: string): Promise<void> {
    await http.delete(`/sales/links/${encodeURIComponent(linkId)}`)
  },

  /** Only the high-confidence suggestions, all or nothing; the whole pairing comes back. */
  async acceptSuggestions(rows: ProductRowInput[]): Promise<{ applied: number; result: ResolveResult }> {
    const { data } = await http.post<unknown>('/sales/links/accept-suggestions', { rows })
    return acceptedEnvelope.parse(data).data
  },

  /** Ignores the codes without a link, all or nothing (Sales 16); the whole pairing comes back. */
  async ignoreProducts(rows: ProductRowInput[], codes: string[]): Promise<{ applied: number; result: ResolveResult }> {
    const { data } = await http.post<unknown>('/sales/links/ignore', { rows, codes })
    return acceptedEnvelope.parse(data).data
  },

  /** Deletes the links of the codes, all or nothing (Sales 18); the pairing comes back with the suggestions. */
  async undoLinks(rows: ProductRowInput[], codes: string[]): Promise<{ applied: number; result: ResolveResult }> {
    const { data } = await http.post<unknown>('/sales/links/undo', { rows, codes })
    return acceptedEnvelope.parse(data).data
  },

  async searchProductOptions(search: string): Promise<ProductOptions> {
    const { data } = await http.get<unknown>('/sales/options/products', { params: { search } })
    return optionsEnvelope.parse(data).data
  },

  /** The review: nothing is written (Sales 05). */
  async previewPosting(body: PostingRequest): Promise<Preview> {
    const { data } = await http.post<unknown>('/sales/postings/preview', body)
    return previewEnvelope.parse(data).data
  },

  /** All or nothing: the stock goes down once (Sales 06). */
  async confirmPosting(body: PostingRequest): Promise<Posting> {
    const { data } = await http.post<unknown>('/sales/postings', body)
    return postingEnvelope.parse(data).data
  },

  async getPosting(id: string): Promise<PostingDetail> {
    const { data } = await http.get<unknown>(`/sales/postings/${id}`)
    return postingDetailEnvelope.parse(data).data
  },

  async listShortfalls(filters: ShortfallsFilters): Promise<Paginated<Shortfall>> {
    const params: Record<string, string | number> = { page: filters.page, page_size: SHORTFALLS_PAGE_SIZE }
    const search = filters.search.trim()
    if (search) params.search = search
    if (filters.reason) params.reason = filters.reason
    const { data } = await http.get<unknown>('/sales/shortfalls', { params })
    const parsed = shortfallsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getShortfallsSummary(): Promise<ShortfallsSummary> {
    const { data } = await http.get<unknown>('/sales/shortfalls/summary')
    return shortfallsSummaryEnvelope.parse(data).data
  },

  /** Oldest posting first, up to what the balance covers (Sales 07; decision 17). */
  async resolveShortfall(itemId: string): Promise<Resolution> {
    const { data } = await http.post<unknown>('/sales/shortfalls/resolve', { item_id: itemId })
    return resolutionEnvelope.parse(data).data
  },

  /** The password goes as typed and is never logged (D2). */
  async reversePosting(postingId: string, payload: ReversalPayload): Promise<PostingDetail> {
    const { data } = await http.post<unknown>(`/sales/postings/${postingId}/reversal`, payload)
    return postingDetailEnvelope.parse(data).data
  },

  /** "Marcar como revenda e adicionar" (Sales 13 D3): the item comes back marked. */
  async markItemAsResale(itemId: string): Promise<ItemOption> {
    const { data } = await http.post<unknown>(`/sales/options/items/${itemId}/resale`)
    return itemOptionEnvelope.parse(data).data
  },

  async updateSettings(rhythm: Rhythm): Promise<SalesSettings> {
    const { data } = await http.patch<unknown>('/sales/settings', { rhythm })
    return settingsEnvelope.parse(data).data
  },
}
