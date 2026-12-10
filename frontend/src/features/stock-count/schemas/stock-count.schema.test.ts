import { describe, expect, it } from 'vitest'

import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { EXECUTIONS, executionDetail, GROUP_OPTIONS, OVERVIEW, RESPONSIBLES, ROUTINES, page } from '../test-support/fixtures'
import { executionSchema } from './execution-detail.schema'
import { executionListSchema } from './execution.schema'
import { groupOptionSchema, overviewSchema, responsibleSchema } from './overview.schema'
import { routineListSchema } from './routine.schema'

const envelope = <T>(data: T) => ({ success: true, data })

describe('stock-count schemas', () => {
  it('accept the answers of the API', () => {
    // Stock-Count 07 · case 03
    expect(successEnvelope(overviewSchema).parse(envelope(OVERVIEW)).data).toEqual(OVERVIEW)
    expect(paginatedEnvelope(routineListSchema).parse({ success: true, ...page(ROUTINES) }).data).toHaveLength(5)
    expect(paginatedEnvelope(executionListSchema).parse({ success: true, ...page(EXECUTIONS) }).data).toHaveLength(6)
    expect(successEnvelope(groupOptionSchema.array()).parse(envelope(GROUP_OPTIONS)).data).toHaveLength(2)
    expect(successEnvelope(responsibleSchema.array()).parse(envelope(RESPONSIBLES)).data).toHaveLength(3)
  })

  it.each([
    ['overview', overviewSchema, OVERVIEW, 'completed_this_month'],
    ['routine', routineListSchema, ROUTINES[0], 'open_execution'],
    ['execution', executionListSchema, EXECUTIONS[0], 'moved_count'],
  ] as const)('reject a %s without a field', (_name, schema, data, field) => {
    // Stock-Count 07 · case 03
    const missing: Record<string, unknown> = { ...data }
    delete missing[field]

    expect(schema.safeParse(missing).success).toBe(false)
  })
})

describe('the reversal in the execution', () => {
  it('reads when and why the count was reversed, and who reversed it', () => {
    // Stock-Count 20 · case 1
    const reversed = executionDetail({ reversed_at: '2026-11-26T12:00:00Z', reversed_by_name: 'Rafael Souza', reversal_reason: 'Contagem feita no depósito errado.' })
    expect(executionSchema.parse(reversed)).toMatchObject({ reversed_at: '2026-11-26T12:00:00Z', reversed_by_name: 'Rafael Souza', reversal_reason: 'Contagem feita no depósito errado.' })
    expect(executionListSchema.parse(EXECUTIONS[0]).reversed_at).toBeNull()
    const missing: Record<string, unknown> = { ...EXECUTIONS[0] }
    delete missing.reversed_at
    expect(executionListSchema.safeParse(missing).success).toBe(false)
  })
})
