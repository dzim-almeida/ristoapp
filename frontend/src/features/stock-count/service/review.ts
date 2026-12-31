// Review, validation and result of an execution, its trail, report and CMV (Stock-Count 11, 12,
// 16, 20, 21, 24 and 32).
import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import { EVENTS_PAGE_SIZE } from '@/features/stock-count/constants'
import { executionSchema } from '@/features/stock-count/schemas/execution-detail.schema'
import { executionItemSchema } from '@/features/stock-count/schemas/item.schema'
import { pendingsPreviewSchema, pendingsSchema } from '@/features/stock-count/schemas/pendings.schema'
import { reviewDraftOutSchema, type ReviewDraftBody, type ReviewDraftOut } from '@/features/stock-count/schemas/review-draft.schema'
import { countReportSchema } from '@/features/stock-count/schemas/report.schema'
import { cmvCyclesSchema, cycleDetailSchema } from '@/features/stock-count/schemas/cmv.schema'
import { itemLotSchema, resultItemSchema, resultSummarySchema } from '@/features/stock-count/schemas/result.schema'
import { roundSchema } from '@/features/stock-count/schemas/round.schema'
import { eventSchema } from '@/features/stock-count/schemas/event.schema'
import type { CountReport } from '@/features/stock-count/schemas/report.schema'
import type { CmvCycles, CycleDetail } from '@/features/stock-count/schemas/cmv.schema'
import type {
  ExcludeItemBody,
  RecountBatchBody,
  RecountBody,
  ReverseCountBody,
  ValidateBody,
} from '@/features/stock-count/schemas/review-actions.schema'
import type { CorrectionBody } from '@/features/stock-count/schemas/correction-form.schema'
import type { LateCountBody } from '@/features/stock-count/schemas/late-count-form.schema'
import type {
  Pendings,
  PendingsPreview,
  Execution,
  ExecutionEvent,
  ExecutionItem,
  ItemLot,
  Paginated,
  Divergence,
  ResultFilters,
  ResultItem,
  ResultSummary,
  Round,
} from '@/features/stock-count/types'
import { toResultParams } from './requests'

const reportEnvelope = successEnvelope(countReportSchema)
const cmvCyclesEnvelope = successEnvelope(cmvCyclesSchema)
const cycleDetailEnvelope = successEnvelope(cycleDetailSchema)
const executionEnvelope = successEnvelope(executionSchema)
const itemEnvelope = successEnvelope(executionItemSchema)
const itemListEnvelope = successEnvelope(executionItemSchema.array())
const resultEnvelope = paginatedEnvelope(resultItemSchema)
const resultSummaryEnvelope = successEnvelope(resultSummarySchema)
const lotsEnvelope = successEnvelope(itemLotSchema.array())
const roundsEnvelope = successEnvelope(roundSchema.array())
const eventsEnvelope = paginatedEnvelope(eventSchema)
const reviewDraftEnvelope = successEnvelope(reviewDraftOutSchema)
const pendingsEnvelope = successEnvelope(pendingsSchema)
const pendingsPreviewEnvelope = successEnvelope(pendingsPreviewSchema)

export const reviewService = {
  /** Only the counted items, in their frozen position; 409 RESULT_NOT_AVAILABLE before the submission. */
  async getResult(id: string, filters: ResultFilters): Promise<Paginated<ResultItem>> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/result`, { params: toResultParams(filters) })
    const parsed = resultEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** Every item of one divergence (the moved ones, the divergent ones), in pages of 100. */
  async listAllResultItems(id: string, divergence: Divergence): Promise<ResultItem[]> {
    const items: ResultItem[] = []
    for (let page = 1; ; page += 1) {
      const { data } = await http.get<unknown>(`/stock-count/executions/${id}/result`, { params: { divergence, page, page_size: 100 } })
      const parsed = resultEnvelope.parse(data)
      items.push(...parsed.data)
      if (page >= parsed.meta.total_pages) return items
    }
  },

  /** The report of a validated count and the cycle it closes (Stock-Count 21 and 32, admin). */
  async getReport(id: string): Promise<CountReport> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/report`)
    return reportEnvelope.parse(data).data
  },

  /** The closed cycles inside a period of operational days, both ends included (Stock-Count 30 and 32, admin). */
  async getCmvCycles(start: string, end: string): Promise<CmvCycles> {
    const { data } = await http.get<unknown>('/stock-count/cmv', { params: { start, end } })
    return cmvCyclesEnvelope.parse(data).data
  },

  /** The cycle that ends at a closing, item by item (Stock-Count 30 and 32, admin). */
  async getCycle(executionId: string): Promise<CycleDetail> {
    const { data } = await http.get<unknown>(`/stock-count/cmv/cycles/${executionId}`)
    return cycleDetailEnvelope.parse(data).data
  },

  async getResultSummary(id: string): Promise<ResultSummary> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/result/summary`)
    return resultSummaryEnvelope.parse(data).data
  },

  async getItemLots(id: string, itemId: string): Promise<ItemLot[]> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items/${itemId}/lots`)
    return lotsEnvelope.parse(data).data
  },

  async getItemRounds(id: string, itemId: string): Promise<Round[]> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items/${itemId}/rounds`)
    return roundsEnvelope.parse(data).data
  },

  async excludeItem(id: string, itemId: string, body: ExcludeItemBody): Promise<ExecutionItem> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/items/${itemId}/exclude`, body)
    return itemEnvelope.parse(data).data
  },

  async requestRecount(id: string, itemId: string, body: RecountBody): Promise<ExecutionItem> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/items/${itemId}/recount`, body)
    return itemEnvelope.parse(data).data
  },

  /** Several items at once, one reason, all or none: the count goes back to in progress a single time. */
  async requestRecountBatch(id: string, body: RecountBatchBody): Promise<ExecutionItem[]> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/recount`, body)
    return itemListEnvelope.parse(data).data
  },

  /** What stops the validation and what only warns (admin, awaiting validation). */
  async getPendings(id: string): Promise<Pendings> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/pendings`)
    return pendingsEnvelope.parse(data).data
  },

  /** The pendings with the labels discarded so far (admin); nothing is written (Stock-Count 16, Revisão 12). */
  async previewPendings(id: string, discards: string[]): Promise<PendingsPreview> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/preview-pendings`, {
      discards: discards.map((portion_id) => ({ portion_id })),
    })
    return pendingsPreviewEnvelope.parse(data).data
  },

  /** The decisions of the review kept on the server (Stock-Count 64, admin). */
  async getReviewDraft(id: string): Promise<ReviewDraftOut> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/review-draft`)
    return reviewDraftEnvelope.parse(data).data
  },

  async saveReviewDraft(id: string, body: ReviewDraftBody): Promise<ReviewDraftOut> {
    const { data } = await http.put<unknown>(`/stock-count/executions/${id}/review-draft`, body)
    return reviewDraftEnvelope.parse(data).data
  },

  async validateExecution(id: string, body: ValidateBody): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/validate`, body)
    return executionEnvelope.parse(data).data
  },

  /** Reverses a validated count (Stock-Count 17): the admin, with the password. */
  async reverseExecution(id: string, body: ReverseCountBody): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/reversal`, body)
    return executionEnvelope.parse(data).data
  },
  // --- result (Stock-Count 12) ---------------------------------------------------------------

  /** The trail, newest first: one page of 50. */
  async listExecutionEvents(id: string, page = 1): Promise<Paginated<ExecutionEvent>> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/events`, { params: { page, page_size: EVENTS_PAGE_SIZE } })
    const parsed = eventsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** A correction: an ad hoc count linked to the completed one (admin). */
  async createCorrection(id: string, body: CorrectionBody): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/corrections`, body)
    return executionEnvelope.parse(data).data
  },
  /** A late count of a closing: the items it left unmeasured (admin, Stock-Count 29 §5). */
  async createLateCount(closingId: string, body: LateCountBody): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${closingId}/late-counts`, body)
    return executionEnvelope.parse(data).data
  },
}
