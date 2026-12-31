import { describe, expect, it } from 'vitest'

import { EXECUTIONS, execution } from '../test-support/fixtures'
import { executionListSchema } from './execution.schema'

describe('execution list schema', () => {
  it('reads the kind of the count and the closing a late count completes (Stock-Count 29)', () => {
    // Stock-Count 32 §7 · ExecutionListOut (kind, closing)
    expect(executionListSchema.parse(execution({ kind: 'closing' }))).toMatchObject({ kind: 'closing', closing: null })
    const late = executionListSchema.parse(execution({ kind: 'late', closing: { id: '6f7a8b9c-0d1e-4f2a-8b3c-4d5e6f708192', code: 'CT-0036' } }))
    expect(late).toMatchObject({ kind: 'late', closing: { code: 'CT-0036' } })
    expect(executionListSchema.safeParse({ ...execution(), kind: 'partial' }).success).toBe(false)
  })

  it('reads the fixtures of the list', () => {
    expect(EXECUTIONS.every((entry) => executionListSchema.safeParse(entry).success)).toBe(true)
  })

  it('reads the name and the display name of a count', () => {
    // Stock-Count 54 · case 15
    const old = execution({ name: null, display_name: 'CT-0040' })
    expect(executionListSchema.parse(old)).toMatchObject({ name: null, display_name: 'CT-0040' })

    const { display_name: _removed, ...withoutDisplayName } = execution()
    expect(executionListSchema.safeParse(withoutDisplayName).success).toBe(false)
  })
})
