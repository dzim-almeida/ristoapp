import { describe, expect, it } from 'vitest'

import { EXECUTIONS, executionDetail, executionInProgress, SALES_DAY } from '../test-support/fixtures'
import { executionSchema } from './execution-detail.schema'
import { executionListSchema } from './execution.schema'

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

describe('the cards of the execution (Stock-Count 56 · case 37)', () => {
  it('reads the responsible and the submission of each card, and accepts an old card without responsible', () => {
    const sent = { submitted_at: '2026-11-24T13:30:00Z', submitted_by_name: 'Rafael Souza' }
    const base = executionInProgress()
    const cards = executionSchema.parse({ ...base, groups: [{ ...base.groups[0], ...sent }, { ...base.groups[1], responsible: null }] }).groups
    expect(cards[0]).toMatchObject({ ...sent, responsible: base.groups[0]!.responsible })
    expect(cards[1]!.responsible).toBeNull()
    expect(cards[1]!.submitted_at).toBeNull()

    const missing: Record<string, unknown> = { ...base.groups[0] }
    delete missing.submitted_at
    expect(executionSchema.safeParse({ ...base, groups: [missing] }).success).toBe(false)
  })
})

describe('the day of sales of a closing (Stock-Count 61 · case 06)', () => {
  it('reads it, and reads as null what an older API does not send', () => {
    expect(executionSchema.parse(executionDetail({ sales_day: SALES_DAY })).sales_day).toEqual(SALES_DAY)
    const older: Record<string, unknown> = { ...executionDetail() }
    delete older.sales_day
    expect(executionSchema.parse(older).sales_day).toBeNull()
  })
})
