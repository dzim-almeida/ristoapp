import { describe, expect, it } from 'vitest'

import { CONTEXT_3_CYCLES, CONTEXT_8_CYCLES, CONTEXT_NO_CYCLE } from '../fixtures'

import { contextSchema } from './context.schema'

describe('contextSchema', () => {
  it.each([
    ['8 cycles', CONTEXT_8_CYCLES],
    ['3 cycles (S1)', CONTEXT_3_CYCLES],
    ['no cycle (S2)', CONTEXT_NO_CYCLE],
  ])('accepts the context with %s', (_name, context) => {
    // Dashboard 07 §12, case 4
    expect(contextSchema.parse(context)).toEqual(context)
  })

  it('refuses an execution_id that is not a UUID', () => {
    const bad = { ...CONTEXT_8_CYCLES, cycles: [{ ...CONTEXT_8_CYCLES.cycles[0], execution_id: 'CT-0082' }] }

    expect(() => contextSchema.parse(bad)).toThrow()
  })

  it('keeps from_at and to_at as text, with the microseconds', () => {
    expect(contextSchema.parse(CONTEXT_8_CYCLES).cycles[0].from_at).toBe(CONTEXT_8_CYCLES.cycles[0].from_at)
  })
})
