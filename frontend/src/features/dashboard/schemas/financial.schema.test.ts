import { describe, expect, it } from 'vitest'

import { FINANCIAL_INCOMPLETE, FINANCIAL_NO_CYCLE, FINANCIAL_READY } from '../fixtures'

import { financialSchema } from './financial.schema'

describe('financialSchema', () => {
  it('accepts the ready answer, the answer with no cycle and the one with an incomplete closing', () => {
    // Dashboard 08 §11, case 1
    for (const data of [FINANCIAL_READY, FINANCIAL_NO_CYCLE, FINANCIAL_INCOMPLETE]) {
      expect(financialSchema.parse(data)).toEqual(data)
    }
  })

  it('refuses a direction and a reason of no comparison that the API does not send', () => {
    const badDirection = { ...FINANCIAL_READY, top: { ...FINANCIAL_READY.top!, cmv: { ...FINANCIAL_READY.top!.cmv, variation: { ...FINANCIAL_READY.top!.cmv.variation!, direction: 'sideways' } } } }
    const badReason = { ...FINANCIAL_READY, top: { ...FINANCIAL_READY.top!, cmv: { variation: null, no_comparison: 'whatever', value: '1' } } }

    expect(() => financialSchema.parse(badDirection)).toThrow()
    expect(() => financialSchema.parse(badReason)).toThrow()
  })
})
