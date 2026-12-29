import { describe, expect, it } from 'vitest'

import { postingDetail, preview, previewItem } from '../fixtures'
import { postingDetailSchema, postingSchema, previewSchema } from './review.schema'

describe('review schemas', () => {
  it('take the PreviewOut and PostingOut of Sales 20, and refuse a missing field', () => {
    // Sales 14 · case 01; Sales 21 · case 1
    expect(previewSchema.safeParse(preview()).success).toBe(true)
    expect(previewSchema.parse(preview({ items: [previewItem({ unit_cost: null })] })).items[0]!.unit_cost).toBeNull()
    const { reversal: _reversal, ...created } = postingDetail()
    expect(postingSchema.safeParse(created).success).toBe(true)
    expect(postingDetailSchema.safeParse(postingDetail()).success).toBe(true)
    expect(
      postingDetailSchema.safeParse(
        postingDetail({ status: 'reversed', reversal: { reversed_at: '2026-11-16T10:02:00-03:00', reversed_by_name: 'Marcos Silva', reason: 'Arquivo errado' } }),
      ).success,
    ).toBe(true)

    const { summary: _summary, ...withoutSummary } = preview()
    expect(previewSchema.safeParse(withoutSummary).success).toBe(false)
    const { products: _products, ...withoutProducts } = postingDetail()
    expect(postingDetailSchema.safeParse(withoutProducts).success).toBe(false)
  })

  it('leave out the balance, minimum and shortfall fields Sales 20 no longer sends', () => {
    // Sales 21 · case 1
    const item = previewSchema.parse(preview({ items: [{ ...previewItem(), shortfall: '1.000', balance_after: '0.000' } as never] })).items[0]!
    expect(Object.keys(item).sort()).toEqual(['category', 'item_id', 'kind', 'name', 'requested', 'total_value', 'unit', 'unit_cost'])
    const parsed = postingDetailSchema.parse({ ...postingDetail(), below_minimum: [], shortfalls_pending: 0 })
    expect(parsed).not.toHaveProperty('below_minimum')
    expect(parsed).not.toHaveProperty('shortfalls_pending')
  })
})
