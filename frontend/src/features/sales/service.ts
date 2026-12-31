import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { IMPORT_TIMEOUT_MS, POSTINGS_PAGE_SIZE } from './constants'
import { closedDaysSchema } from './schemas/closed-days.schema'
import { importResultSchema, periodCheckSchema } from './schemas/import.schema'
import { acceptedSchema, itemOptionSchema, linkSchema, productOptionsSchema, resolveSchema } from './schemas/pairing.schema'
import { missingDaysSchema, postingListSchema, postingsSummarySchema, salesStatusSchema, settingsSchema } from './schemas/posting.schema'
import { postingDetailSchema, postingSchema, previewSchema } from './schemas/review.schema'
import type { ReversalPayload } from './schemas/reversal.schema'
import type {
  ClosedDay,
  ItemOption,
  Posting,
  PostingDetail,
  PostingRequest,
  Preview,
  ColumnMapping,
  ImportResult,
  LinkInput,
  MissingDays,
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
  SalesRange,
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
const closedDaysEnvelope = successEnvelope(closedDaysSchema)
const missingDaysEnvelope = successEnvelope(missingDaysSchema)

/** The sales days of GET /sales/postings and its summary: only the ends in use. */
function toRangeParams({ from, to }: SalesRange): Record<string, string> {
  return { ...(from ? { sales_from: from } : {}), ...(to ? { sales_to: to } : {}) }
}

/** Parameters of GET /sales/postings (Sales 08 §5): only the filters in use. */
export function toListParams(query: PostingsQuery): Record<string, string | number> {
  const params: Record<string, string | number> = {}
  if (query.status) params.status = query.status
  if (query.source) params.source = query.source
  const search = query.search.trim()
  if (search) params.search = search
  Object.assign(params, toRangeParams({ from: query.salesFrom, to: query.salesTo }))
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

  /** The cards, all of the same range of sales days (decision 262). */
  async getPostingsSummary(range: SalesRange): Promise<PostingsSummary> {
    const { data } = await http.get<unknown>('/sales/postings/summary', { params: toRangeParams(range) })
    return summaryEnvelope.parse(data).data
  },

  /** The days nobody posted nor marked, newest first (Sales 40; only the admin). */
  async getMissingDays(): Promise<MissingDays> {
    const { data } = await http.get<unknown>('/sales/missing-days')
    return missingDaysEnvelope.parse(data).data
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
  async previewPosting(body: PostingRequest, { partial = false }: { partial?: boolean } = {}): Promise<Preview> {
    // In the URL: an API before Sales 35 ignores the parameter and refuses an unknown field (F13)
    const { data } = await http.post<unknown>('/sales/postings/preview', body, partial ? { params: { partial: true } } : undefined)
    return previewEnvelope.parse(data).data
  },

  /** Records the consumption the recipes expect; the stock does not change (Sales 20). */
  async confirmPosting(body: PostingRequest): Promise<Posting> {
    const { data } = await http.post<unknown>('/sales/postings', body)
    return postingEnvelope.parse(data).data
  },

  async getPosting(id: string): Promise<PostingDetail> {
    const { data } = await http.get<unknown>(`/sales/postings/${id}`)
    return postingDetailEnvelope.parse(data).data
  },

  /** Only `{ reason }`: the stock does not change (Sales 20 D6). */
  async reversePosting(postingId: string, payload: ReversalPayload): Promise<PostingDetail> {
    const { data } = await http.post<unknown>(`/sales/postings/${postingId}/reversal`, payload)
    return postingDetailEnvelope.parse(data).data
  },

  /** "O faturamento está certo": the revenue without the products that have no value (Sales 31). */
  async confirmValue(postingId: string): Promise<PostingDetail> {
    const { data } = await http.post<unknown>(`/sales/postings/${postingId}/value-confirmation`)
    return postingDetailEnvelope.parse(data).data
  },

  /** "São vendas diferentes": the pairs stop being pending (Sales 27). */
  async confirmOverlap(postingId: string, otherIds: string[]): Promise<PostingDetail> {
    const { data } = await http.post<unknown>(`/sales/postings/${postingId}/overlap-confirmation`, { posting_ids: otherIds })
    return postingDetailEnvelope.parse(data).data
  },

  /** The marked days of [start, end], by day (Sales 26). */
  async listClosedDays(start: string, end: string): Promise<ClosedDay[]> {
    const { data } = await http.get<unknown>('/sales/closed-days', { params: { start, end } })
    return closedDaysEnvelope.parse(data).data
  },

  async markClosedDays(start: string, end: string): Promise<ClosedDay[]> {
    const { data } = await http.post<unknown>('/sales/closed-days', { start, end })
    return closedDaysEnvelope.parse(data).data
  },

  async unmarkClosedDay(day: string): Promise<void> {
    await http.delete(`/sales/closed-days/${encodeURIComponent(day)}`)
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
