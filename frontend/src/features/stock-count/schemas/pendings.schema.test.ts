import { describe, expect, it } from 'vitest'

import { PENDINGS } from '../test-support/fixtures'
import { pendingsPreviewSchema, pendingsSchema } from './pendings.schema'

describe('pendings schema', () => {
  it('reads the pendings, the warnings and the completeness of the review', () => {
    // Stock-Count 19 · case 01
    const parsed = pendingsSchema.parse(PENDINGS)
    expect(parsed.required.map((pending) => pending.kind)).toEqual(['recount', 'surplus_above_tolerance', 'used_label_found'])
    expect(parsed.warnings).toHaveLength(4)
    expect(parsed).toMatchObject({ completeness: 'complete', missing_items: 0 })
    expect(pendingsSchema.safeParse({ ...PENDINGS, completeness: 'whole' }).success).toBe(false)
    expect(pendingsSchema.safeParse({ ...PENDINGS, required: [{ ...PENDINGS.required[0], reason: 'moved' }] }).success).toBe(false)
  })

  it('refuses the warning "recounted after the cut", which the server no longer sends (Stock-Count 58 · case 14)', () => {
    const [first] = PENDINGS.warnings
    const kinds = ['order_open_at_cut', 'order_completed_while_measuring', 'consumption_below_estimate', 'purchase_after_marker']
    for (const kind of kinds) expect(pendingsSchema.safeParse({ ...PENDINGS, warnings: [{ ...first, kind }] }).success).toBe(true)
    expect(pendingsSchema.safeParse({ ...PENDINGS, warnings: [{ ...first, kind: 'recounted_after_cut' }] }).success).toBe(false)
  })

  it('reads how a used label left the stock and the reading to reverse (Stock-Count 31)', () => {
    const used = pendingsSchema.parse(PENDINGS).required.find((pending) => pending.kind === 'used_label_found')
    expect(used).toMatchObject({ exit: 'reading', use_id: expect.any(String) })
    expect(pendingsSchema.safeParse({ ...PENDINGS, required: [{ ...used, exit: 'moved' }] }).success).toBe(false)
  })

  it('reads the labels not found, with the hint of the validator (Q4C, decision 154)', () => {
    const parsed = pendingsSchema.parse(PENDINGS)
    expect(parsed.unread_labels).toEqual([])
    const unread = {
      item: PENDINGS.required[1]!.item,
      label: { portion_id: '11111111-2222-4333-8444-555555555555', lot_code: 'L-0250', label: 'Porção 4', label_code: 'L-0250-4' },
      portioning: 'portions',
      quantity: '1.000',
      lot_expired: true,
      suggested: 'discarded',
    }
    expect(pendingsSchema.parse({ ...PENDINGS, unread_labels: [unread] }).unread_labels[0]).toMatchObject({ suggested: 'discarded', lot_expired: true })
    expect(pendingsSchema.safeParse({ ...PENDINGS, unread_labels: [{ ...unread, suggested: 'perda_por_validade' }] }).success).toBe(false)
  })

  it('reads the items missing at a closing and the closing a late count completes (decision 145)', () => {
    const parsed = pendingsSchema.parse({ ...PENDINGS, missing_at_closing: [PENDINGS.required[0]!.item], closing: null })
    expect(parsed.missing_at_closing).toHaveLength(1)
    expect(parsed.closing).toBeNull()
  })

  it('reads the pendings with the discards of a preview, the discarded labels listed apart (Stock-Count 16, Revisão 12)', () => {
    const unread = {
      item: { id: '33333333-4444-4555-8666-777777777777', name: 'Molho de Tomate Rústico' },
      label: { portion_id: '11111111-2222-4333-8444-555555555555', lot_code: 'L-0250', label: 'Porção 4', label_code: 'L-0250-4' },
      portioning: 'portions' as const,
      quantity: '1.000',
      lot_expired: true,
      suggested: 'discarded' as const,
    }
    const parsed = pendingsPreviewSchema.parse({ ...PENDINGS, discarded_labels: [unread] })
    expect(parsed).toHaveProperty('discarded_labels', [unread])
    expect(pendingsPreviewSchema.safeParse({ ...PENDINGS }).success).toBe(false)
  })
})
