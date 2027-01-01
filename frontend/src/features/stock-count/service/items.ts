// Items of an execution: progress, measurement, labels in the count and the excluded items
// (Stock-Count 10, 11 and 19).
import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import { executionSchema } from '@/features/stock-count/schemas/execution-detail.schema'
import { countLabelReadSchema, countLabelSchema, executionItemSchema, labelOwnerSchema } from '@/features/stock-count/schemas/item.schema'
import type { MeasurementsBody } from '@/features/stock-count/schemas/measurement-form.schema'
import type {
  CountLabel,
  CountLabelRead,
  Execution,
  ExecutionItem,
  ItemsQuery,
  Paginated,
} from '@/features/stock-count/types'
import { type CountLabelBody, toItemsParams } from './requests'

const executionEnvelope = successEnvelope(executionSchema)
const itemsEnvelope = paginatedEnvelope(executionItemSchema)
const itemEnvelope = successEnvelope(executionItemSchema)
const countLabelReadEnvelope = successEnvelope(countLabelReadSchema)
const labelOwnerEnvelope = successEnvelope(labelOwnerSchema)
const countLabelsEnvelope = successEnvelope(countLabelSchema.array())

export const itemsService = {
  async listExecutionItems(id: string, query: ItemsQuery): Promise<Paginated<ExecutionItem>> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items`, { params: toItemsParams(query) })
    const parsed = itemsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** Every item of the count, or of one group, in pages of 100 (up to 1000): the labels per group (Stock-Count 19). */
  async listAllExecutionItems(id: string, groupId: string | null = null): Promise<ExecutionItem[]> {
    const items: ExecutionItem[] = []
    for (let page = 1; ; page += 1) {
      const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items`, { params: { ...(groupId && { group_id: groupId }), page, page_size: 100 } })
      const parsed = itemsEnvelope.parse(data)
      items.push(...parsed.data)
      if (page >= parsed.meta.total_pages) return items
    }
  },

  /** One item read again (a version conflict, an item that left the count). */
  async getExecutionItem(id: string, itemId: string): Promise<ExecutionItem> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items/${itemId}`)
    return itemEnvelope.parse(data).data
  },

  /** PATCH with the version read: the server refuses an old one (ITEM_VERSION_CONFLICT). */
  async saveMeasurements(id: string, itemId: string, body: MeasurementsBody): Promise<ExecutionItem> {
    const { data } = await http.patch<unknown>(`/stock-count/executions/${id}/items/${itemId}`, body)
    return itemEnvelope.parse(data).data
  },
  // --- labels in the count (Stock-Count 19) -------------------------------------------------------

  /** One reading for the whole count: the label goes to its own item, which becomes counted. */
  async readCountLabel(id: string, body: CountLabelBody): Promise<CountLabelRead> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/labels`, body)
    return countLabelReadEnvelope.parse(data).data
  },

  /** The item and the lot of a label, before it is read: the pot whose weight is asked. Writes nothing. */
  async getLabelOwner(body: CountLabelBody): Promise<{ itemName: string; lotCode: string }> {
    const params = 'code' in body ? { code: body.code } : { lot_id: body.lot_id, portion_number: body.portion_number }
    const { data } = await http.get<unknown>('/inventory/labels/by-code', { params })
    const { lot } = labelOwnerEnvelope.parse(data).data
    return { itemName: lot.item_name, lotCode: lot.code }
  },

  /** The labels of an item: the read ones and, in the open count, the expected ones not read. */
  async listItemLabels(id: string, itemId: string): Promise<CountLabel[]> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items/${itemId}/labels`)
    return countLabelsEnvelope.parse(data).data
  },

  async removeItemLabel(id: string, itemId: string, portionId: string): Promise<void> {
    await http.delete(`/stock-count/executions/${id}/items/${itemId}/labels/${portionId}`)
  },

  async startExecution(id: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/start`)
    return executionEnvelope.parse(data).data
  },

  /** The admin's finalization (decision 193): same route as the old submission. The last day of sales goes
   * only when the screen showed it; null is "confirm later" (Stock-Count 59). */
  async finalizeExecution(id: string, lastSalesDay?: string | null): Promise<Execution> {
    const url = `/stock-count/executions/${id}/submit`
    const { data } = lastSalesDay === undefined ? await http.post<unknown>(url) : await http.post<unknown>(url, { last_sales_day: lastSalesDay })
    return executionEnvelope.parse(data).data
  },

  /** Confirms or corrects the last day of sales of a finalized closing (Stock-Count 59). */
  async setSalesDay(id: string, lastSalesDay: string): Promise<Execution> {
    const { data } = await http.patch<unknown>(`/stock-count/executions/${id}/sales-day`, { last_sales_day: lastSalesDay })
    return executionEnvelope.parse(data).data
  },

  /** The card submission (Stock-Count 50 §4.2): the count stays in progress. */
  /** "Reabrir grupo" (Stock-Count 71). The answer differs by role and every screen reads the count again. */
  async reopenCard(executionId: string, cardId: string): Promise<void> {
    await http.post<unknown>(`/stock-count/executions/${executionId}/cards/${cardId}/reopen`)
  },

  async submitCard(executionId: string, cardId: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${executionId}/cards/${cardId}/submit`)
    return executionEnvelope.parse(data).data
  },

  /** Reassign a card, or assume it with one's own id (Stock-Count 51 §4.2, decision 196). */
  async assignCard(executionId: string, cardId: string, responsibleId: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${executionId}/cards/${cardId}/assign`, { responsible_id: responsibleId })
    return executionEnvelope.parse(data).data
  },

  async assignExecution(id: string, responsibleId: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/assign`, { responsible_id: responsibleId })
    return executionEnvelope.parse(data).data
  },

  async cancelExecution(id: string, reason: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/cancel`, { reason })
    return executionEnvelope.parse(data).data
  },
  /** The excluded items have their own block (Stock-Count 06 D11): up to 100. */
  async listExcludedItems(id: string): Promise<ExecutionItem[]> {
    const page = await this.listExecutionItems(id, { groupId: null, status: 'excluded', search: '', page: 1, pageSize: 100 })
    return page.data
  },
}
