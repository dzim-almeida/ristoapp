import { describe, expect, it } from 'vitest'

import { postingDetail, preview } from '../fixtures'
import { postingDetailSchema, previewSchema } from './review.schema'

describe('review schemas', () => {
  it('take a full PreviewOut and PostingDetailOut, and refuse a missing field', () => {
    // Sales 14 · case 01
    expect(previewSchema.safeParse(preview()).success).toBe(true)
    expect(postingDetailSchema.safeParse(postingDetail()).success).toBe(true)
    expect(postingDetailSchema.safeParse(postingDetail({ status: 'reversed', reversal: { reversed_at: '2026-11-16T10:02:00-03:00', reversed_by_name: 'Marcos Silva', reason: 'Arquivo errado' } })).success).toBe(true)

    const { summary: _summary, ...withoutSummary } = preview()
    expect(previewSchema.safeParse(withoutSummary).success).toBe(false)
    const { shortfalls_pending: _pending, ...withoutPending } = postingDetail()
    expect(postingDetailSchema.safeParse(withoutPending).success).toBe(false)
  })
})
