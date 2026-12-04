import { describe, expect, it } from 'vitest'

import { PENDINGS } from '../fixtures'
import { pendingsSchema } from './pendings.schema'

describe('pendings schema', () => {
  it('reads the pendings, the warnings and the completeness of the review', () => {
    // Stock-Count 19 · case 01
    const parsed = pendingsSchema.parse(PENDINGS)
    expect(parsed.required.map((pending) => pending.kind)).toEqual(['recount', 'surplus_above_tolerance', 'used_label_found'])
    expect(parsed.warnings).toHaveLength(5)
    expect(parsed).toMatchObject({ completeness: 'complete', missing_items: 0 })
    expect(pendingsSchema.safeParse({ ...PENDINGS, completeness: 'whole' }).success).toBe(false)
    expect(pendingsSchema.safeParse({ ...PENDINGS, required: [{ ...PENDINGS.required[0], reason: 'moved' }] }).success).toBe(false)
  })
})
