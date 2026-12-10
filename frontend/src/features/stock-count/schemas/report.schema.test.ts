import { describe, expect, it } from 'vitest'

import { successEnvelope } from '@/shared/api/envelope'

import { PARTIAL_REPORT, REPORT } from '../test-support/fixtures'
import { countReportSchema } from './report.schema'

describe('countReportSchema', () => {
  it('accepts the complete report, the partial one and a report without a cycle, one status of each kind', () => {
    // Stock-Count 21 · case 1
    const envelope = successEnvelope(countReportSchema)
    expect(envelope.parse({ success: true, data: REPORT }).data).toEqual(REPORT)
    expect(countReportSchema.parse(PARTIAL_REPORT).completeness).toBe('partial')
    expect(countReportSchema.parse({ ...REPORT, cycle: null, cycle_status: 'first_closing' }).cycle).toBeNull()
    for (const cycle_status of ['closed', 'incomplete', 'first_closing', 'not_a_closing']) expect(countReportSchema.safeParse({ ...REPORT, cycle_status }).success).toBe(true)
    expect(countReportSchema.safeParse({ ...REPORT, cycle_status: 'open' }).success).toBe(false)
    // A gap the screen does not know is text, never an error
    expect(countReportSchema.parse({ ...REPORT, items: [{ ...REPORT.items[0]!, sales_gaps: ['new_code'] }] }).items[0]!.sales_gaps).toEqual(['new_code'])
    expect(countReportSchema.safeParse({ ...REPORT, completeness: 'whole' }).success).toBe(false)
  })
})
