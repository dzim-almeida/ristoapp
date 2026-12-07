// HTTP of the dashboard: the context and the six sections. Each response is validated with the
// schema of its owner (the context here; each section's spec for its own answer).
import type { ZodType } from 'zod'

import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

import type { SectionName } from './constants'
import { cleanQuery } from './utils'
import { contextSchema, type Context } from './schemas/context.schema'

const contextEnvelope = successEnvelope(contextSchema)

export const dashboardService = {
  async getContext(): Promise<Context> {
    const { data } = await http.get<unknown>('/dashboard/context')
    return contextEnvelope.parse(data).data
  },

  async getSection<T>(name: SectionName, query: Record<string, string | undefined>, schema: ZodType<T>): Promise<T> {
    const { data } = await http.get<unknown>(`/dashboard/${name}`, { params: cleanQuery(query) })
    return successEnvelope(schema).parse(data).data
  },
}
