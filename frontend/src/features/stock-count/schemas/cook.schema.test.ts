import { describe, expect, it } from 'vitest'

import { cookExecutionEntry, cookExecution } from '../test-support/fixtures'
import { cookExecutionListSchema, cookExecutionSchema } from './cook.schema'

describe('the answers of the cook (Stock-Count 57)', () => {
  it('reads the list entry without responsible, progress nor groups', () => {
    // Stock-Count 57 · case 08
    const parsed = cookExecutionListSchema.parse({ ...cookExecutionEntry(), responsible: { id: 'x', name: 'Y' }, progress: { total: 1 }, groups: [] })
    expect(parsed).not.toHaveProperty('responsible')
    expect(parsed).not.toHaveProperty('progress')
    expect(parsed).not.toHaveProperty('groups')
    expect(parsed.cards).toHaveLength(1)
    expect(cookExecutionSchema.parse(cookExecution()).instructions).toBe('Contar primeiro a geladeira do salão.')
  })

  it('refuses a status the server never sends to the cook', () => {
    // Stock-Count 57 · case 09
    expect(cookExecutionListSchema.safeParse({ ...cookExecutionEntry(), status: 'completed' }).success).toBe(false)
    expect(cookExecutionListSchema.safeParse({ ...cookExecutionEntry(), status: 'awaiting_validation' }).success).toBe(true)
  })
})
