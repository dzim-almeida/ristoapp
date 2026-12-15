// Routines, previews and the ad hoc count (Stock-Count 09).
import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'
import { executionSchema } from '@/features/stock-count/schemas/execution-detail.schema'
import { selectionPreviewSchema } from '@/features/stock-count/schemas/preview.schema'
import { routinePreviewSchema, routineSchema } from '@/features/stock-count/schemas/routine-detail.schema'
import type { SelectionBody } from '@/features/stock-count/schemas/ad-hoc-form.schema'
import type { RoutineBody } from '@/features/stock-count/schemas/routine-form.schema'
import type { Execution, Routine, RoutinePreview, SelectionPreview } from '@/features/stock-count/types'
import { type CreateExecutionBody, type RoutinePreviewBody } from './requests'

const routineEnvelope = successEnvelope(routineSchema)
const routinePreviewEnvelope = successEnvelope(routinePreviewSchema)
const executionEnvelope = successEnvelope(executionSchema)
const selectionPreviewEnvelope = successEnvelope(selectionPreviewSchema)

export const routinesService = {
  async getRoutine(id: string): Promise<Routine> {
    const { data } = await http.get<unknown>(`/stock-count/routines/${id}`)
    return routineEnvelope.parse(data).data
  },

  async createRoutine(body: RoutineBody): Promise<Routine> {
    const { data } = await http.post<unknown>('/stock-count/routines', body)
    return routineEnvelope.parse(data).data
  },

  /** PATCH: only the fields that changed. */
  async updateRoutine(id: string, body: Partial<RoutineBody>): Promise<Routine> {
    const { data } = await http.patch<unknown>(`/stock-count/routines/${id}`, body)
    return routineEnvelope.parse(data).data
  },

  async setRoutineStatus(id: string, status: 'active' | 'paused'): Promise<Routine> {
    const { data } = await http.patch<unknown>(`/stock-count/routines/${id}/status`, { status })
    return routineEnvelope.parse(data).data
  },

  async previewRoutine(body: RoutinePreviewBody): Promise<RoutinePreview> {
    const { data } = await http.post<unknown>('/stock-count/routines/preview', body)
    return routinePreviewEnvelope.parse(data).data
  },

  /** "Iniciar": idempotent on the server; the responsible only when the default one was disabled. */
  async startOccurrence(routineId: string, scheduledFor: string, responsibleId?: string): Promise<Execution> {
    const body = responsibleId ? { scheduled_for: scheduledFor, responsible_id: responsibleId } : { scheduled_for: scheduledFor }
    const { data } = await http.post<unknown>(`/stock-count/routines/${routineId}/occurrences`, body)
    return executionEnvelope.parse(data).data
  },

  async cancelDay(routineId: string, scheduledFor: string, reason: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/routines/${routineId}/occurrences/cancel`, { scheduled_for: scheduledFor, reason })
    return executionEnvelope.parse(data).data
  },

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
