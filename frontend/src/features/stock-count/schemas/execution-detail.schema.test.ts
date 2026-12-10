import { describe, expect, it } from 'vitest'

import { EXECUTIONS, executionDetail } from '../test-support/fixtures'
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
