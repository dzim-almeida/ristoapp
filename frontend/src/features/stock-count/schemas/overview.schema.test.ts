import { describe, expect, it } from 'vitest'

import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { EXECUTIONS, GROUP_OPTIONS, OVERVIEW, RESPONSIBLES, page } from '../test-support/fixtures'
import { executionListSchema } from './execution.schema'
import { groupOptionSchema, overviewSchema, responsibleSchema } from './overview.schema'

const envelope = <T>(data: T) => ({ success: true, data })

describe('stock-count schemas', () => {
  it('accept the answers of the API', () => {
    // Stock-Count 07 · case 03
    expect(successEnvelope(overviewSchema).parse(envelope(OVERVIEW)).data).toEqual(OVERVIEW)
    expect(paginatedEnvelope(executionListSchema).parse({ success: true, ...page(EXECUTIONS) }).data).toHaveLength(6)
    expect(successEnvelope(groupOptionSchema.array()).parse(envelope(GROUP_OPTIONS)).data).toHaveLength(2)
    expect(successEnvelope(responsibleSchema.array()).parse(envelope(RESPONSIBLES)).data).toHaveLength(4)
  })

  it.each([
    ['overview', overviewSchema, OVERVIEW, 'completed_this_month'],
    ['execution', executionListSchema, EXECUTIONS[0], 'moved_count'],
  ] as const)('reject a %s without a field', (_name, schema, data, field) => {
    // Stock-Count 07 · case 03
    const missing: Record<string, unknown> = { ...data }
    delete missing[field]

    expect(schema.safeParse(missing).success).toBe(false)
  })

  it('accept an overview without the routine counters, and drop the ones an old server still sends', () => {
    // Stock-Count 54 · case 13
    const { today, in_progress, awaiting_validation, completed_this_month, last_complete_count_at } = OVERVIEW

    expect(overviewSchema.safeParse({ today, in_progress, awaiting_validation, completed_this_month, last_complete_count_at }).success).toBe(true)
    const parsed = overviewSchema.parse({ ...OVERVIEW, scheduled_today: 4, overdue: 1 })
    expect(parsed).toEqual(OVERVIEW)
    expect(parsed).not.toHaveProperty('scheduled_today')
  })

  it('accept a cook as a responsible', () => {
    // Stock-Count 54 · case 14
    const cook = RESPONSIBLES.find((person) => person.role === 'cook')!

    expect(responsibleSchema.parse(cook)).toEqual(cook)
    expect(responsibleSchema.safeParse({ ...cook, role: 'owner' }).success).toBe(false)
  })
})
