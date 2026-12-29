// The executions outside the overview list: the detail, the selection preview and the creation.
import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'
import { executionSchema } from '@/features/stock-count/schemas/execution-detail.schema'
import { selectionPreviewSchema } from '@/features/stock-count/schemas/preview.schema'
import type { SelectionBody } from '@/features/stock-count/schemas/new-count-form.schema'
import type { Execution, SelectionPreview } from '@/features/stock-count/types'
import { type CreateExecutionBody } from './requests'

const executionEnvelope = successEnvelope(executionSchema)
const selectionPreviewEnvelope = successEnvelope(selectionPreviewSchema)

export const executionsService = {
  async getExecution(id: string): Promise<Execution> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}`)
    return executionEnvelope.parse(data).data
  },

  async previewSelection(body: SelectionBody): Promise<SelectionPreview> {
    const { data } = await http.post<unknown>('/stock-count/executions/preview', body)
    return selectionPreviewEnvelope.parse(data).data
  },

  async createExecution(body: CreateExecutionBody): Promise<Execution> {
    // null is the server's default (the caller, blind): it is not sent
    const payload = Object.fromEntries(Object.entries(body).filter(([key, value]) => value !== null || key === 'instructions'))
    const { data } = await http.post<unknown>('/stock-count/executions', payload)
    return executionEnvelope.parse(data).data
  },
}
